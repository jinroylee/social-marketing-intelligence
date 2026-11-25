## H5-R1-C4 — Invalid mypy option values
Situation: The types stage fails (exit 2) when mypy reports an unknown option in `[tool.mypy]`. mypy also reports other configuration problems on stderr, for example `follow_imports = "bogus"` (invalid choice) or `ignore_missing_imports = "maybe"` (not a boolean). The stage ignores these and exits 0. With an invalid `follow_imports`, mypy then also checks unchanged files and can fail on errors in them, which breaks "an unchanged file is not checked".
Requirement: R10: "`[tool.mypy]` with an unknown key … stage exits non-zero with the tool's message."
Options:
  (a) any mypy configuration diagnostic on stderr (a line `<file>: [mypy]: …`) fails the types stage with exit 2 and the tool's message; mypy's own nonzero code still wins;
  (b) only an unknown option fails the stage (as today); other bad values stay the developer's problem.
Proposal: orchestrator and Validator: (a), a bad configuration value is the same class as an unknown key and the fix is one pattern.
Checked facts: both reviewers reproduced all three cases; the fix is in the child text of the types stage in tools/check.py.

## H5-R1-C7 — `--static` together with `--parallel`
Situation: `tools/check.py --static --parallel` exits 0, runs only the static stages and drops `--parallel` without a message. `--static` skips the `database`, `python` and `coverage` stages, and `--parallel` is only an option of the python stage. No contract row names the pair.
Requirement: AC1: "`--parallel` asks for a parallel python stage"; R9: invalid input exits 2 with the fixed INPUT_INVALID line.
Options:
  (a) refuse the pair as invalid input: exit 2 with INPUT_INVALID before the guard runs (argparse mutually exclusive group), documented in docs/development.md and tools/AGENTS.md;
  (b) keep the behaviour and document that `--parallel` has no effect with `--static`.
Proposal: orchestrator: (a), explicit input is never dropped silently.
Checked facts: both options need only the parser in tools/check.py and one docs sentence.
