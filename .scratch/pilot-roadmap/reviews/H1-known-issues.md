# H1 — known issues at closure (product-owner decision, 2026-11-17)

H1 used 5 review rounds plus 1 extra round granted by the product owner. The product owner decided that findings accepted in round 6 are recorded here and not corrected. H1 is **not PASS**: it is closed with known issues and still needs the product owner's protected-change sign-off.

Review head `06156b1` (product files last changed at `faa8d34`). Votes: `reviews/H1-r6/tally.txt`. Each finding's reproduction is in `reviews/H1-r6/candidates.md` and its correction instruction (for a later ticket) is in `reviews/H1-r6/validator-vote.md`.

| ID | Severity | Tag | Known issue |
| --- | --- | --- | --- |
| H1-R6-C1 | MAJOR | spec-intent | The ES `default` spelling of `node:process` (`import p from 'node:process'`, `import {default as p}`, namespace `.default`) is not normalised, so an added `process.exit` reached through it is not refused. |
| H1-R6-C2 | MINOR | doc-drift | `docs/development.md` and `tools/h1/AGENTS.md` do not name the `suite` export or the default-export spellings in the closed recognition boundary. |
| H1-R6-C3 | MINOR | text-unicode | String-literal import specifiers (`import {"test" as x}`) resolve as plain `test`. |
| H1-R6-C4 | MINOR | text-unicode | A valid multi-byte character split across two pipe reads is shown as U+FFFD on the text-only stdout fallback; the log bytes are unaffected. Introduced by the round-5 C4 correction. |

Closed without a known issue: H1-R6-C5 (rejected, 3 NOT REAL); H1-R6-C6 (intended: duplicate-title categories are test, it, describe/suite and context — `answers/H1-r6-decisions.md`).

Operational note (not a review finding): the full local pytest run took 22m27s at `06156b1` (19m55s at `7c72e7b`); `.github/workflows/checks.yml` sets `timeout-minutes: 20`.
