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
