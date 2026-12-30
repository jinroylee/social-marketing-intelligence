# Template conventions
Placeholders: {T} ticket id (T01), {SPEC} spec path, {R} round number, {BASE} ticket baseline SHA,
{HEAD} review head SHA, {PATHS} extra notes. Rendered tickets are saved in harness/state/tickets/.
Every rendered ticket ends with the secrets rule, verbatim:
Secrets rule: never open, cat, grep or otherwise print .env, .env.* or any other untracked secret/credential file; search with `git grep` or with explicit tracked paths only, and never print environment variable values.
Isolation (review side = review lead, hunters, voters, gate examiner, Validator): never open orchestration-state.md,
implementor/, answers/, issues/, dispatch/, harness/state/ledger.jsonl, harness/state/holdout/, other roles' playbooks,
reviews/interrupted/, or earlier vote files. Contract files in contracts/ are neutral and may be read.
Lessons: each role reads only its own harness/lessons/<role>.jsonl (active lines).
