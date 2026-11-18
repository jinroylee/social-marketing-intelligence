# H2 decided findings

| ID | Claim | Decision |
|---|---|---|
| H2-R1-C1 | Writer refused for any tracked secret-named file (real repo tracks `.env.example`) | ACCEPT (r1), BLOCKER |
| H2-R1-C2 | Reader refuses a tracked symlink to an in-tree directory | ACCEPT (r1), BLOCKER |
| H2-R1-C3 | New tests read the private `implementor/H2-integration-handoff.md`, absent in readers | ACCEPT (r1), BLOCKER |
| H2-R1-C4 | `npm ci --userconfig=/dev/null --globalconfig=/dev/null` fails, so no role can be created | ACCEPT (r1), BLOCKER |
| H2-R1-C5 | ADR 0024 link into `implementor/` makes every reader refuse; refusal names no path | ACCEPT (r1), MAJOR; Answerer: fix the ADR link, report source document and target (R126) |
| H2-R1-C6 | Writer refresh fast-forwards and rewrites the record before the revision check | ACCEPT (r1), MAJOR |
| H2-R1-C7 | A `layout.json` change to a role's inputs/label/credential env yields drift and refuses status/refresh/remove | CLOSED r1: intended refusal; documented retirement/recreation workflow required (Answerer, R127) |
| H2-R1-C8 | `run`/`remove` on an absent role initialise the layout and chmod it before refusing | Answerer r1: in scope, no side effects (R128) |
| H2-R1-C9 | Dispatch handoff and execution share one outputs path with incompatible exclusivity | Answerer r1: in scope, separate `dispatches/` and `runs/` namespaces (R129) |
| H2-R1-C10 | Docs omit contract-required interfaces and policies | ACCEPT (r1), MINOR |
| H2-R1-C11 | Docs rows asserted only by keyword checks | ACCEPT (r1), MINOR |
| H2-R1-C12 | Acceptance evidence omits the lock-separation probe outcome | Answerer r1: in scope, attempt-bound receipt (R130) |
| H2-R1-C13 | Durable-doc link regex gives false and missed matches | REJECT (r1) |
| H2-R1-C14 | Containment checks are lexical and case-sensitive; case aliases defeat them | ACCEPT (r1), BLOCKER |
| H2-R1-C15 | Credential-looking token in optional input metadata accepted and echoed | REJECT (r1) |
| H2-R1-C16 | Argv credential screen misses some spellings and false-matches pytest ids | ACCEPT (r1), MINOR |
| H2-R1-C17 | Empty `--run-id ''` silently replaced by a generated id | ACCEPT (r1), MINOR |
| H2-R1-C18 | Lone surrogates in metadata give exit 1 instead of exit 2 | ACCEPT (r1), MINOR |
| H2-R1-C19 | A named pipe at `layout.json` (or state/roles file) makes commands hang | ACCEPT (r1), MINOR |
| H2-R1-C20 | Earlier-vote exclusion matches three basenames only | ACCEPT (r1), MINOR |
| H2-R1-C21 | Lifecycle output lacks `schema_version`; run child/signal results lack `status` | ACCEPT (r1), MINOR |
| H2-R2-C1 | Credential screen narrowed after r1: keyword-DSN / non-leading `password=` accepted | ACCEPT (r2), MAJOR |
| H2-R2-C2 | Run child/signal results still carry no `status` (H2-R1-C21 second half) | ACCEPT (r2), MINOR |
| H2-R2-C3 | Writer accepts a tracked symlink to the external holdout path | ACCEPT (r2), MINOR |
| H2-R2-C4 | `refresh` of an absent role initialises and chmods the layout before refusing | Answerer r2: in scope, no mutation (R131) |
| H2-R2-C5 | Non-UTF-8 tracked document / file name raises an unclassified exception; cleanup skipped | ACCEPT (r2), MINOR |
| H2-R2-C6 | Over-long path gives `invalid_input` with exit 1 | Answerer r2: exit 1 intended (R10); reason `unsupported_path` (R132) |
| H2-R2-C7 | Vote-file exclusion still a finite basename list | Answerer r2: in scope, vote-token grammar (R133) |
| H2-R2-C8 | `docs/development.md` over-states `lock_probe` retention for direct runs | ACCEPT (r2), MINOR |
| H2-R3-C1 | Writer holdout-link refusal is lexical and case/alias-sensitive | ACCEPT (r3), MINOR |
| H2-R3-C2 | ENAMETOOLONG on composed/derived paths is not `unsupported_path` | ACCEPT (r3), MINOR |
| H2-R3-C3 | `credential_token` lookbehind is ASCII-only; bracketed pytest ids refused next to non-ASCII characters | ACCEPT (r3), MINOR |
| H2-R3-C4 | Docs and AGENTS.md omit the round-2 writer-link refusal | ACCEPT (r3), MINOR |
| H2-R3-C5 | Failed reader preparation at `base.mkdir()` leaves `sources/<role>` writable while the previous generation reports ready | ACCEPT (r3), MINOR |
| H2-R3-C6 | Non-UTF-8 Git names under hidden or excluded paths refuse every reader | Answerer r3: intended whole-tree strict UTF-8, exit 1 `unsupported_git_path`; document and test (R134) |
| H2-R4-C1 | `credential_token` Unicode lookbehind hides `password=` glued to a non-ASCII letter | ACCEPT (r4), MINOR |
| H2-R4-C2 | Writer holdout-link check stats host paths; unrelated tracked links refuse (EACCES/ELOOP/ENAMETOOLONG/NUL) | ACCEPT (r4), MINOR |
| H2-R4-C3 | CLI loads layout before argument validation; invalid input exits 1 when layout is missing | Answerer r4: argument syntax first, exit 2 (R135) |
| H2-R4-C4 | `..` after a host symlink collapsed lexically in the writer holdout-link check | ACCEPT (r4), MINOR |
| H2-R4-C5 | `status` reports `drift` for a ready reader during `refresh` | Answerer r4: status reports exit 1 `busy` during lifecycle ownership (R136) |
| H2-R4-C6 | Pre-child run-output `mkdir` failure drops the observed `lock_probe` receipt | ACCEPT (r4), MINOR |
