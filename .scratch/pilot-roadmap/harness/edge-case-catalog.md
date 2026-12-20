# Edge-case catalog

Harness v2, section 2. Every ticket contract has an **edge-case table**. For each class below that
applies to the spec, the table has at least the listed rows. Each row is a concrete input and
the exact expected output (value, error code, or "no change"). Mark a class not applicable only
with a one-line reason.

A class enters this catalog when it occurs in 2 or more tickets (section 7). Each class cites
the findings that put it here. The Retrospector proposes new rows; the orchestrator merges them.

## C1 text-unicode — text matching, normalization, tokenization
Origin: S07-R1-F4, S07-R2-F3, S07-R2-D1, S07-R2-F1, S07-R3-F1, S07-R3-V1.
Applies when: the code matches, splits, normalizes, compares or indexes human text.
Required rows:
1. CJK term attached to Latin text and Latin term attached to CJK (`Aster는`, `Asterの新作`, `新作Aster`).
2. Latin term that is a prefix or substring of a longer word (`aster` in `asterisk`), both directions.
3. Accented and composed vs decomposed forms (`Café` NFC vs NFD; `cafe` vs `café`; `caféine`).
4. Full-width and half-width forms; NFKC-changed characters.
5. Case folding where it differs from lower-casing (`ß`, Turkish `İ`).
6. One-character CJK term and a Korean particle after the term.
7. Empty string, whitespace only, punctuation only, emoji only.
8. Exclusion/negation text (`-term`, `not term`, `without term`) — must not become a positive interest.

## C2 composition-order — filters, caps, bounds, windows, overrides
Origin: S07-R1-F1, S07-R1-F2, S07-R1-F3, S07-R2-D2, S02-R2-F3.
Applies when: the code combines a filter or explicit input with a cap, limit, window, page or default.
Required rows:
1. Explicit filter plus derived scope: the explicit input still restricts the result (it is never dropped or overridden).
2. Cap/limit applied with a window/date filter: state which applies first and the result count.
3. Metamorphic: adding a constraint never adds results (`results(q ∧ c) ⊆ results(q)`).
4. Input that exceeds a bound: bounded result with a diagnostic, or the named error — not an unhandled exception.
5. Partial configuration (one table/section present, another absent): the bound is not widened.
6. Graph or seed inputs that switch between literal and derived semantics.
7. An explicit per-call bound beside a configured setting is tested below, equal to and above the setting, and every calculation reads the explicit value; a value above the setting gives the named error before any work. (S09-R1-C1, S07-R1-F1)
8. An owner read with an internal cap, page or prefix (LIMIT, first N) is tested with more items than the cap and the wanted item behind it; the item is reached or counted as waiting, and a deadline at a page boundary still counts the unread candidates. (S09-R1-C3, S09-R2-C3, S07-R1-F2, S07-R1-F5)
9. Feature pairs: each new configuration table, flag or mode, together with each installed feature that wraps, rewrites or bounds the same state (supplementation, resume, schedules), gets one row that states the result or the named error. (H5-R1-C7, S11-R1-C4)
10. (response-size, S17-R1-C5, S17-R2-C1, S17-R3-C1): For a response with a hard byte cap (the API's 1,048,576 bytes), list every field that grows with stored or requested data (ID lists, nested items, echoed request or scope values). One budget covers the whole response, each cut list reports its full count and a truncated flag, and the worst page (every list full, the longest echoed value, one near-cap item) is tested through the real route at the smallest, default and largest admitted bound with HTTP 200 as the expected result. Size the worst input in reply bytes: text in U+0001 (6 bytes per code point after the JSON escape), repeated members of set lists, and each value that the response sends more than one time. Apply the budget to every read that carries the field, sibling reads included, through one registration point. (S12-R1-C8, S12-R2-C2, S12-R2-C3, S12-R3-C1, S12-R3-C2, S12-R3-C3, S12-R3-C9)
11. (cursor acceptance, S12-R3-C5, S14-R1-C8): Each paged read accepts every `next_cursor` it returns, for each producer path, kept legacy paths and a cursor row with a damaged stored value included. Expected: the next page, or the named cursor error, never 503.

## C3 hostile-input — parsers, CLI, config, file paths
Origin: S02-R1-F1, S02-R1-F2, S02-R2-F1, S02-R2-F2, H3-R1-C3, H3-R3-C1, H3-R5-C1.
Applies when: the code parses TOML/JSON/argv/env, reads paths, converts numbers, or reads stored JSON or text back from a database.
Required rows:
1. Deep nesting beyond the supported depth.
2. Abbreviated or prefix-matching CLI flags (argparse `allow_abbrev`).
3. Very large integers (more than 4,300 digits) and out-of-range numbers.
4. Very long paths; path traversal (`..`); symlinks if paths are resolved. Also case and Unicode-form aliases on case-insensitive volumes, and `..` after a symlinked component. (H2-R1-C14, H2-R3-C1, H2-R4-C4)
5. Empty file, missing key, wrong type, duplicate key.
6. Very large input size (rows, bytes) against the documented limit.
7. For each read that decodes stored JSON, tamper every field the same loader reads, with SQL on real PostgreSQL. Values: integers of 5000 digits, both signs (control: exactly 4300 digits, both signs); `10**400` and `-10**400`; `1e400`; nesting depth 10,000 (control: depth 5,000; PostgreSQL rejects about 19,000 and deeper); out-of-range UTC conversions `9999-12-31T23:59:59-05:00` and `0001-01-01T00:00:00+05:00`; a boolean or a string in place of a number. Expected: the public read returns, the projection is null (unrecorded), the documented class applies, and nothing raises at the driver decode, the loader or the projection. (S02-R1-F1, S02-R2-F1, H1-R1-C12, S19-R1-C1, S19-R2-C1, S19-R3-C1) Cover every loader on the read path, including existing owner loaders that decode in the database driver, and make the server's readable bound equal the client's bound. (S10-R1-C6, S10-R1-C7, S10-R2-C3, S10-R2-C4, S10-R2-C5, S10-R3-C3) Apply the same values to source-record times and counts that a ranker or bucket rule converts: a time with no UTC value and a count above the stored bound are unknown inputs, never an exception. (S09-R2-C2, S10-R1-C7, S11-R1-C5) Put a list and an object (`[]`, `{}`) in each field that a closed-set membership test reads (an actor `kind`, a status, a phase): the value reads as null or unknown, never `TypeError: unhashable`. Cover the stored values of the producers that the read reaches through an owner, not only the task row (the publication coverage, the ingestion run `waiting`, the source policy `expires_at`). (S13-R1-C3, S13-R1-C4, S13-R1-C5, S13-R2-C1, S13-R2-C6, S13-R2-C11, S13-R4-C4, S13-R5-C4) Include the lookup row that a paged read reads for its cursor. A loader that turns an oversized number into a string must give the unreadable marker, not human text. (S14-R1-C7, S14-R1-C8, S14-R1-C10, S14-R2-C2) (S15-R1-C4, S15-R2-C4, S15-R2-C5, S15-R3-C10: stored times and `selected_support_ids` in the K1 reads and the removal path; a removal command that reads a damaged time must still remove the prose.)
8. When the tool reads another language (JavaScript, SQL, TOML, shell), decide in the contract how it is read: a real locked parser, or a closed grammar with a parser as oracle. One row per lexical form (comments, regex, templates, escapes, numeric forms, keywords as member names). A hand-written scanner that needs a second sibling correction is replaced, not patched. (H3-R3-C1, H3-R4-C2, H3-R5-C1, H3-R6-C1)
9. Each recognition predicate (is this a function, a schema file, a leaf) has a near-miss control row: the constant, the import, the other file name, the grouped spelling. (H3-R1-C3, H3-R1-C4)
10. (S17-R3-C1): A request or scope value that the public parser accepts and the response echoes is tested with the longest accepted spelling (a timestamp with 300,000 fractional digits parses). Expected: the echo is the normalized or bounded value, or the named error comes before any work. (S12-R2-C1, S12-R4-C1)
11. (state bounds, S17 gate fix GF1): For each stored or client-chosen state the code reads back (cursor state: counts, queue depth, position, list length, ordinal), one row per field with the value one above its bound, a 4,300-digit value and a negative value. Expected: the named error (`invalid_graph_cursor`), no row written, no other exception. (S17 only; a second ticket confirms the class)
12. (unstorable text, H2-R1-C18, S12-R3-C6, S12-R3-C8): Each text field that the code stores, from a command or from a provider, gets U+0000 and a lone surrogate. Expected: a command gives 400 with its named reason before any write; provider output gets the documented failure state; never 503 and never a row left in progress.

## C4 doc-drift — docs, ADRs, AGENTS.md, ERD
Origin: S01-R1-F1, S03-R2-F1, S07-R2-F2, S06-R1-F2 (part).
Applies to every ticket that changes behaviour, interfaces, persistence or operations.
Required rows:
1. Each changed public behaviour → the doc/ADR/AGENTS.md that states it, and the new text.
2. Each version label, code list or limit that docs repeat → the value docs must show.
3. When a second version or mode is added, each sentence in a touched section that states an old-version rule names its version or carries the exception. (S19-R1-C2, S19-R2-C2)
4. When a ticket installs a feature that active docs call absent or future, run `git grep` for the absence phrases and add one row per hit with the new text or the reason to keep it. (S09-R1-C5, S03-R2-F1, S10-R1-C11) Include planning files (implementation-roadmap, traceability) and sentences that still describe only the old behaviour (for example "source order only"); for a rendered file, record whether to regenerate it or to keep it as a planning snapshot. (S11-R1-C8, S11-R1-C9, S11-R2-C5) When a ticket splits or joins an action, grep also the flow words of the old action (approve, queue, acknowledge, the route and button names) in every user document, not only the route pattern. (S14-R1-C6, S14-R2-C4)
5. Each command or step the docs tell a developer to run, including a failure-reproduction step, is run once as written (with a forced failure for a reproduction step); the stated outcome holds and git status stays clean. (H4-R1-C1, H4-R1-C2, H5-R1-C8, H5-R2-C2) A human checklist step that is not run in the ticket has its expected outcome proved with the real client module (which view holds the field, whether the control is disabled). (S14-R2-C5)
6. (S17-R1-C6, S17-R3-C5): Each number the ticket adds, moves or quotes in a contract row (installed-table count, member bound, cap) is searched with git grep in every doc and planning file; each hit shows the new value or states which bound it names.
7. (existing-test pins, S11 incident EXISTING TEST PINS THE FAILURE-CODE SET, S17-R1-C6, S13 incident CONTRACT RISK FLAGS MISSED EXISTING TESTS): Before the plan gate, git grep `tests/` for each count, set, visible text and module list that the ticket changes: the installed-table count, the API route count and route set, a code set, the visible text of a code that a screen now shows as catalog text, and a module list that a test helper copies. Each hit is one contract Risk flags line with its exact edit, so one owner question covers all of them. (S13-R2-C12, S13-R3-C1) Include each changed owner signature or behaviour, each error code whose check order changes, each count of calls to a shared helper and each git grep test that forbids a new name. (S14: the list was too short five times, S14-Q5b to Q8b)
8. (docs over-claim, S13-R2-C8, S15-R1-C5, S15-R1-C6): Each docs sentence with an absolute word (every, all, never, bounds, immutable) about a bound or set that the ticket touches gets one row with the counterexample from the code (a count that the limit does not bound; the exception to "immutable") and the corrected sentence. Check ADRs that the ticket's own change makes false. (S16 citations: S16-R1-C5, S16-R2-C7, S16-R2-C8, S16-R3-C7)

## C5 registry-drift — code lists that must agree across modules
Origin: S03-R1-V1, S06-R1-F2, H3-R1-C11, H3-R6-C2.
Applies when: the ticket adds or changes reason codes, failure codes, status values, kinds or allowlists.
Required rows:
1. Each new or changed code → every emitter and every consumer, and the consumer's behaviour for it. (S10-R1-C9, S10-R2-C6) Include codes that a pattern rule forwards (suffix `not_found`) and each client text in each language. (S12-R1-C9, S12-R3-C11) (S15-R3-C7: an installed answer reason, `cost_scope_not_found`, had no catalog text; third ticket for the `*_not_found` pattern.)
2. An unknown code at the consumer → the documented fallback (not a masked or dropped reason). (S10-R1-C9, S10-R2-C6)
3. When a test helper and the checked tool read one grammar, or two checks share flags, use one shared reader, or add rows on which the two readers must differ (slot-only exclusions must not leak into a literal check). (H3-R1-C11, H3-R2-C1, H3-R6-C2)
4. A code that one module stores from another module's output round-trips the owner's complete code set through the stored-reason registry and the reader unchanged; a code outside the set is stored as a registered code. (S09-R1-C6, S06-R1-F2)
5. When the repository already has a rule for a fact (a date, a status, a bound), call it or move it to its owner. A second copy needs rows on which the copies must agree. (S10-R2-C1, S10-R3-C1, H3-R1-C11, H3-R2-C1) A read predicate that says a stored value is executable or allowed (`intact`, `allowed_actions`, `resumable`) calls the admission validators; rows: the most unusual admitted value keeps the action, each admission-refused value removes it. (S13-R2-C9, S14-R1-C9, S14-R1-C11, S14-R2-C3) (S16 citations: S16-R1-C2, S16-R3-C3: a value that a read marks unreadable is refused by every command, tick and worker gate, also on a value the owner wrote)
6. (display total over a schema, S12-R3-C11, S13-R2-C12, S13-R3-C1, S13-R4-C9, S13-R5-C1): When an AC says that every text of a screen uses catalog keys, declare every visible leaf of the reads that the screen shows in one display schema, with one kind per leaf (code, ID, time, count, flag, data, record, list). One total display function renders each leaf: null, unreadable, wrong type and unknown code each have a catalog text, and no branch shows a raw code or JSON. Rows: render every code of every owner set at every leaf (nested objects included) in each locale; assert the catalog text, no code token in any element text, no catalog text equal to its code, and that the visited leaves equal the schema leaves. Fixtures give each coded field a non-null value. A site-by-site fix is not a correction of this class. Data, count and text-template leaves get real owner output too: a valid value never reads unreadable, and an owner template that holds a code shows the catalog text. (S14-R1-C2, S14-R1-C5) (S16 citations: S16-R3-C6, S16-R4-C5: one row renders the real producer's key set with every optional part set)

## C6 behaviour-change — existing paths and consumers
Origin: S02-R2-F4, S06-R1-F1.
Applies when: the ticket changes a function, command or table that existing code already uses.
Required rows:
1. Each existing caller → its result before and after (unchanged, or the intended change).
2. Side effects on startup or read paths (no eager directory creation, no writes on read).
3. Each refusal (exit 1 or 2) leaves layout, state, checkout and permissions byte-identical; argument validation comes before the first filesystem access. (H2-R1-C6, H2-R1-C8, H2-R2-C4, H2-R4-C3)
4. A failure must leave recorded state: rows at the first step, before any checkpoint holds the state, and at a later step, for each exception kind (named code, real OSError such as an unwritable payload root, wrong-type input, other Exception); one total boundary covers all kinds. (S09-R1-C4, S09-R2-C1, S09-R3-C3, S11-R1-C2, S11-R1-C3, S11-R2-C1)
5. A rule keyed on legacy versus new data gets rows per era (legacy row, new row), per change (key added, removed or changed) and per task kind; a legacy exemption applies only to legacy rows, and a new row never gets a legacy status. (S11-R1-C1, S11-R1-C6; docs twin C4.3: S19-R1-C2, S19-R2-C2)
6. (status paths, S17-R1-C2, S17-R3-C4): Each status path of one result (ok, empty, restart_required, refused) reports the same envelope keys and the limits of a normal page, with counts 0 and reached false where nothing was read; one row per status path and per item and cursor combination (no item with a cursor). (S17 only; a second ticket confirms the class)
7. (one owner view per body, S13-R2-C10): When a read shows an object that an owner read also builds (coverage, progress, a publication), every field of that object in one response body comes from the same owner view, not a raw column beside it. Row: the state where the owner view and the raw column differ (a recoverable task after a fault between the publication commit and completion); expected: the body equals the owner read in each field. (S13 only; a second ticket confirms the class)
8. (clock source, S13-R4-C1, S13 holdout gate 1 group G13): Each comparison of a database time (`now()`, an owner `checked_at`, a policy `expires_at`) with a process clock gets rows with the process clock 10 ms and 1 s behind the database clock, and one ahead. Expected: the documented state (governed, with its data), never withheld and never an exception. A test clock that moves only Python time does not move a database-time rule; a row that needs an expired value stores a time that is already past in database time. (S13 only; a second ticket confirms the class)
9. (request replay order, S12-R1-C1, S12-R1-C2, S12-R4-C3, S14-R1-C4, S14-R2-C1): For each command with a request ID, tool adapters included, the order is authority, existence, saved request, then checks of current state. Rows: the same ID with each body field changed gives the named conflict, also while a later refusal is true (changed digest, damaged scope, synthetic target, missing approval); an exact replay is `duplicate` over damaged or withdrawn state; the same ID on each other command; a refused command keeps no claim.
10. (check then write, S09-R1-C2, S14-R1-C1): For each identity, target or uniqueness rule, the contract names the owner lock that holds the check and the write. Row: two concurrent calls both pass the check (a barrier or seam); expected: exactly one write and the named refusal for the other. A read in an adapter before the owner call is not a rule.
11. (retired page parity, S13 parity check items PC-F1 and PC-F2, S14 parity check items PC-F1 to PC-F4): For each retired page, list every fact, action, link, control, empty state and recovery step, and each kept page that shows a state that the ticket splits. One row per item: where the new screen has it, or the decision that drops it.
12. (view freshness, S14-R1-C3, S15-R2-C2, S15-R2-C7, S15-R3-C4, S15-R3-C6): For each view that shows data from a read (inline log, inspector, list page, standalone page), one row where the served object changes after the first read (an answer in progress ends, a thread is deleted, a cursor row is removed, a source is withdrawn). Fire focus and the timer. Expected: the view shows the new state with no page load, one extra read for each change and no other poll, an older response never replaces a newer one, and a late refusal of thread A never clears thread B.
13. (client reducer with several event sources, S15-R1-C1, S15-R1-C2, S15-R2-C1, S15-R3-C1, S16-R1-C1, S16-R2-C2, S16-R2-C3, S16-R3-C1, S16-R4-C4, S16-H0-E90): Each state fact (a pending save, an unknown result, a retained conflict) has a start event and every end event, taken from the rule text. Rows: each pair of events in both orders; two tabs with equal and different texts; a lost response; a read that starts before and arrives after a state change; a positive oracle per rule (not only 'nothing broke'); a table of the controls offered per reached state, with each event that is not offered fired and ignored.

## C7 real-entry environment — tools that launch programs or are launched by other tools
Origin: H1-R1-C2, H1-R1-C4, H2-R1-C4, H2-A1, H2-A2, H2-A3, H2-A6, H2-A8, H3 holdout 2026-11-24, H5-R1-C2.
Applies when: the code starts external programs (uv, npm, pytest, ps, python) or is itself started through `uv run`, a wrapper or a managed environment.
Required rows:
1. The documented invocation, run from the control checkout with the caller's VIRTUAL_ENV set and a foreign virtual environment's `bin` first on PATH.
2. The variables the tool itself exports (for example PYTEST_ADDOPTS, PYTHONPYCACHEPREFIX, SMI_CHECK_BASE) present while its own tests run.
3. Real executable names and versions (python3, python3.X, the installed npm's config rules), not only names the test fixtures use.
4. Output written before a framed runner starts (warnings from the launcher) against the log-accounting rule.
5. One non-stub launch of each external program, without databases when possible.
6. A holdout or review copy of the tree receives the untracked tool dependencies that the tool needs (locked node_modules), and a smoke call proves the tool runs in the copy; a fail-closed read error must not hide mutation results; and copied files are owner-writable when the source tree is read-only (0444 readers). (H3 holdout, 2026-11-24; H5-R1-C2; S11-R2-C2)



## C8 fixture realism and test oracles — fixtures, derived fields, expected values
Origin: S10-R1-C1, S10-R2-C1, S10-R3-C2, H5-R1-C3.
Applies when: the contract installs fixtures by hand, or derives a field from stored rows.
Required rows:
1. Each hand-installed fixture names the real producer that writes such rows. Each derived field has a row with rows that the producer writes, including its multi-entity shapes (several posts in one observation).
2. Expected values are literals or come from an independent rule, never from the implementation's own query.
3. An assertion over every item also asserts that the set of items is not empty.
4. Each expected value a contract row states, including one that a correction's contract edit adds or widens, has a test assertion, and a near-miss control that drops the value fails. (S19-R1-C4, H4-R2-C2)
5. (S17 gate fix GF4, holdout gate defects E11, E12, E33, E21): After an Answerer decision or constraint changes a value or a meaning (a count, who is an item), each contract row oracle and each holdout assertion that states the old value is listed and amended before the next gate; a row whose expected cell contradicts a binding constraint line is a gap. Also list each pair of rows whose expected cells conflict (a rule for all tests against a row that prescribes SQL copies). (S12-R2-C7)
6. (owner keys, S13-R2-C7): Each key that a projection or a client test stub reads from an owner value names the owner line that writes that key (git grep the emitter). A row runs the real producer for each state the owner writes and asserts that the projected key is non-null and equal to the owner value. A stub key that no producer writes, or a stub value of another type than the producer writes, is a test defect. (S14-R1-C2, S14-R1-C5)
