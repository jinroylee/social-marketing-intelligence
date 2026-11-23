## H3-A — Which console-script targets count as "defined"?
Situation: The docs freshness check reads command names such as `smi-ingest` in documentation. It must confirm that the command exists. The check today accepts a target that is only a constant (`main = 5`) or a plain import (`import os as main`). Both are agreed to be rejected. One question is open.
Requirement: "`smi-ingest`/`smi-review` are declared in `[project.scripts]` and their target function is defined"
Options:
  (a) Also accept a re-export (`from other_module import main`) and an alias (`main = other_function`) — fewer false alarms when someone moves the function and re-exports it; an alias to a non-function is not caught.
  (b) Accept only a real function definition in the target module — stricter; a valid re-export gives a false alarm, and a maintainer must change the target in the project file.
  (c) other: give the rule.
Proposal: the Validator recommends (a): the check reads code statically and cannot see through a re-export.
Earlier decision: none.
Checked facts: Both real targets are plain function definitions (`src/smi_ingestion/cli.py:24`, `src/smi_review/server.py:117`), so (a) and (b) give the same result on today's repository.

## H3-B — Do the extra words of a sub-command count as commands?
Situation: `smi-ingest` has sub-commands such as `inspect`. The `inspect` sub-command takes one more word: `account` or `content`. Today the check does not accept `smi-ingest account` (it is not a real command). The agreed fix makes the rule "choices of a parser that has no sub-commands" apply per parser, not once per program. Read literally, the `inspect` parser then counts, and `smi-ingest account` would pass.
Requirement: "the literal `choices` of the first positional `add_argument` of a parser that has no subparsers"
Options:
  (a) Only the top-level parser's choices count — `smi-ingest account` stays an error, which is right because the real command is `smi-ingest inspect account`.
  (b) Every parser without sub-commands counts, including `inspect` — `smi-ingest account` would pass although it is not valid usage; the check gets looser.
  (c) other: give the rule.
Proposal: the Validator suggests (a) as the conservative choice. It asks that the existing command examples in the contract keep their results.
Earlier decision: none.
Checked facts: `src/smi_ingestion/cli.py:45-48` builds `inspect` as a sub-command with `choices=["account", "content"]` and no sub-commands of its own (`git grep` at the review head).
