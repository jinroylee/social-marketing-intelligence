# H2 focused acceptance review (H2-accept-r1) — Answerer items

The full candidate text, with reproductions, is in .scratch/pilot-roadmap/reviews/H2-accept-r1/candidates.md. Context: acceptance corrections H2-A1..A7 are in .scratch/pilot-roadmap/reviews/H2-accept/accepted.md; the real paired acceptance run (attempt 5, .scratch/pilot-roadmap/reviews/H2-accept/attempt5/evidence.json) is complete. These three items are gaps that the attempt-5 environment did not hit. The real layout path is ASCII (/Users/makinarocks/smi-h2) and the operator shell sets no extra uv variables.

## C1 — uv environment variables beyond the six dropped names
Managed execution removes VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON and UV_PROJECT_ENVIRONMENT from managed children (A6). Other uv or tooling variables set in the caller's shell (for example UV_NO_PROJECT, UV_FROZEN, UV_PYTHON_PREFERENCE, RUST_LOG) still reach the child and can change selection or add output before the runner's first frame.
Question: must the managed run remove every uv variable that changes environment selection or output (in scope: fix now), only the selection variables that A6 names (out of scope: record a known issue), or is the operator responsible for a clean shell?

## C2 — PATH keeps the control checkout's virtual environment
A bare `python` or `pytest` command inside a managed run resolves through the inherited PATH to the control checkout's virtual environment and imports the control checkout's source, not the role's tree.
Question: is PATH an "equivalent environment selection" variable that the managed run must clean (the role's own environment bin first, the caller's virtual-environment bin removed), or must callers always name the role's interpreter (current behaviour), with a documented limit?

## C3 — non-ASCII layout path and the overlap witness
The overlap witness never matches the role's pytest process when the layout's environment path contains non-ASCII characters and `ps` runs in the C locale.
Question: is a non-ASCII layout root in scope for acceptance (fix now), or out of scope with the ASCII-path requirement stated as a documented limit?
