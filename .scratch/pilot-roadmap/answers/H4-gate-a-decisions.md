## H4-L
DECISION: a
RULE: Run H4 on the harness lane as written: no holdout tests, lenses L1 and L3 only, at most 2 rounds, and 0 changed lines under src/.
WHY: H4 changes no product code, schema or API, and H5 already ran on this lane.

## H4-Q1
DECISION: a
RULE: Use one fixed, documented test profile with no per-example time limit and 100 examples per generated test.
WHY: A time limit fails on a busy serial run, and 100 is the tool default with full coverage.

## H4-Q2
DECISION: b, with the stop-and-ask fallback from c
RULE: Turn the cache off and point the tool's storage at a temporary directory set by the test library; do not change .gitignore, and if a .hypothesis/ directory still appears in the repository, stop and ask.
WHY: This keeps the tree clean with no protected change; a sign-off stays available only if the redirect fails.

## H4-Q3
DECISION: a
RULE: Add tests/edge_cases/AGENTS.md with a sibling CLAUDE.md that is a relative symlink to it, for sign-off at close.
WHY: A shared test-helper library has a distinct role, and the repository rule requires the pair.
