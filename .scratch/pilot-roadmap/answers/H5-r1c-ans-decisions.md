## H5-R1-C4
DECISION: (a)
RULE: The types stage fails with exit 2 and the tool's message when mypy reports any configuration diagnostic, and mypy's own nonzero exit code still takes priority.
WHY: A bad configuration value can make the stage check the wrong files, so it must stop the check the same way an unknown key does.

## H5-R1-C7
DECISION: (a)
RULE: The check refuses `--static` together with `--parallel` as invalid input with exit 2 and the fixed invalid-input line before any stage runs, and the docs state that the two options cannot be combined.
WHY: An explicit option must not be dropped without a message; the developer learns at once that the request makes no sense.
