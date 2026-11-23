# H3 review round 1 — Answerer items (intent only)

Context: H3 review round 1 produced 12 candidates, all accepted by vote and all to be corrected. Two correction details depend on intent that the contract does not state. Binding sources: the contract `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/contracts/H3-contract.md` (AC4 Command, constraint 24), your earlier decisions `answers/H3-plan-gate.md`, `answers/H3-r0-decisions.md`, `answers/H3-r1-decisions.md`, and the constraints `reviews/H3-constraints.md` (44). Full candidate text (no votes) is in `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/reviews/H3-r1/candidates.md`, candidates C3, C7 and C8.

## Item A — C3: what counts as a "defined function" for a console-script target

- Contract words (AC4 Command): `smi-ingest`/`smi-review` resolve when they are "declared in `[project.scripts]` and their target function is defined".
- Fact at the review head: the freshness tool accepts any module-level binding with the target name. A target that is only `main = 5` or `import os as main` passes. The real targets are plain `def main` (`src/smi_ingestion/cli.py:24`, `src/smi_review/server.py:117`).
- Agreed correction (no decision needed): a target that is only a literal constant or a plain `import X [as name]` is not a defined function and gives `Missing command`.
- Question: do these two forms count as a defined function?
  1. A re-export, `from M import main` in the target module.
  2. An alias, `main = other_callable` in the target module.
  (a) Both count (the static check cannot see through them; rejecting could fail a valid re-export). (b) Only a `def` / `async def` in the target module counts. (c) Another rule: give it.

## Item B — C7 and C8: does a sub-parser count as "a parser that has no subparsers"

- Contract words (AC4 Command, constraint 24): the subcommands of a program include "the literal `choices` of the first positional `add_argument` of a parser that has no subparsers", as a union over its entry file and the repository files that it imports.
- Fact at the review head: the tool applies one program-wide flag. If any parser of the program calls `add_parser`, no parser's choices are used. The agreed correction makes the property per parser object (so one parser with subparsers no longer hides the choices of another parser, and two parsers with the same variable name in different functions are separate).
- Open point: `src/smi_ingestion/cli.py:48` has `inspect = commands.add_parser("inspect")` and `inspect.add_argument("kind", choices=["account", "content"])`. The `inspect` parser has no subparsers of its own. Read literally, once the property is per parser, `account` and `content` become valid subcommand words of `smi-ingest` in a documentation span such as `smi-ingest account`.
- Question: does a parser that was created by `add_parser` count?
  (a) No: only a parser that was not created by `add_parser` (a top-level parser) contributes its positional choices. `smi-ingest account` stays a `Missing command`.
  (b) Yes: every parser without subparsers contributes. `smi-ingest account` resolves.
  (c) Another rule: give it.
- Whichever you choose: rows R36, R111, R113, R114 and R115 must keep their results.

Give the decision as neutral wording and a contract row or constraint the Implementor can follow (new rows start at R150, new constraints at 45).
