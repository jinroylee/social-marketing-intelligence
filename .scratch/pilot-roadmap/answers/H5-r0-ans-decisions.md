## H5-G-Q1
DECISION: (a); this widens the edit scope of earlier decision H5-Q7.
RULE: The Implementor may also change the expectation lines of the two tests named in the card (the stage arrays and the pytest-command selection), changes nothing else in them, and lists each edit with file, lines and reason for owner sign-off at close.
WHY: The edits follow directly from the named stages that H5-Q7 chose; hiding a stage to keep old tests green would undo that choice.

## H5-G-Q2
DECISION: (a)
RULE: Each worker takes locks only in its own database and filters its lock observations to that database; the cluster-wide view is not required to hide other workers.
WHY: It is the isolation that one database for each worker can give; one cluster for each worker goes beyond the requirement.

## H5-G-Q3
DECISION: (a)
RULE: The changed-file list for the types stage includes new untracked Python files under src/ and tools/, and a type error in one of them fails the check.
WHY: A new file is where a new error is most likely, and the developer must not need to stage a file to get a true result.

## H5-G-Q4
DECISION: (a)
RULE: Deleted paths are left out of the changed-file list, and when no changed Python file remains the types stage passes and records a count of 0 files.
WHY: A deletion adds no type error, and the recorded 0 shows that the stage ran and had nothing to check.
