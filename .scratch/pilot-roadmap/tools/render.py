#!/usr/bin/env python3
"""Render a harness template to a ticket file.
Usage: python3 .scratch/pilot-roadmap/tools/render.py [--route ROLESKEY:DISPATCH_ID | --writer2] <template-name|--body=FILE> <out-name> KEY=VALUE ...
Writes tools/tickets/<out-name>.txt; appends the secrets rule and the herdr completion protocol; fails on an unfilled {PLACEHOLDER}.
Legacy (no --route): result file dispatch/<out-name>.result.md.
Second writer (--writer2, X1; not with --route): a legacy ticket for `implementor2`. The result path is absolute, because this
writer works in its own worktree, and the ticket ends with a fixed note on its worktree, branch, database and limits.
H2 managed (--route, activated 2026-11-18): the ticket is also written to the route's exact request.txt, the
completion points at the route's result.md and must carry role/generation/dispatch_id identity lines, effective
source/input/output overrides are appended, and tools/tickets/<out-name>.route.json records the route for
dispatch.sh and wait.sh. Protected templates are unchanged; these notes supersede their old paths."""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
SECRETS = ("Secrets rule: never open, cat, grep or otherwise print .env, .env.* or any other untracked secret/credential "
           "file; search with `git grep` or with explicit tracked paths only, and never print environment variable values.")
WRITER2_TREE, WRITER2_BRANCH, WRITER2_DB = "/Users/makinarocks/smi-b", "integration/pilot-roadmap-b", "H2_IMPLEMENTOR2_DB"
args = [a for a in sys.argv[1:] if a != "--writer2"]
writer2 = "--writer2" in sys.argv[1:]
route = None
if writer2 and "--route" in args:
    sys.exit("--writer2 and --route exclude each other: the second writer has no managed route")
if args and args[0] == "--route":
    from route import route as resolve
    key, _, dispatch_id = args[1].partition(":")
    route = resolve(key, dispatch_id)
    if route is None:
        sys.exit(f"route unavailable for {args[1]} (role not managed/ready or bad dispatch id)")
    if Path(route["request"]).exists() or Path(route["result"]).exists():
        sys.exit(f"dispatch id already used: {route['request']}")
    args = args[2:]
# `--body FILE` in place of a template name renders a hand-written ticket body (no new template file is added).
text = Path(args[0].split("=", 1)[1]).read_text() if args[0].startswith("--body=") else (R / "harness/templates" / f"{args[0]}.md").read_text()
values = dict(kv.split("=", 1) for kv in args[2:])
values.setdefault("SCOPE", ""); values.setdefault("PATHS", "")
out = re.sub(r"\{([A-Z]+)\}", lambda m: values[m.group(1)] if m.group(1) in values else m.group(0), text)
left = re.findall(r"\{[A-Z]+\}", out)
if left: sys.exit(f"unfilled placeholders: {sorted(set(left))}")
dest = R / "tools/tickets" / f"{args[1]}.txt"
result = route["result"] if route else f".scratch/pilot-roadmap/dispatch/{args[1]}.result.md"
if writer2:
    result = f"{R}/dispatch/{args[1]}.result.md"
completion = (R / "harness/templates/COMPLETION.md").read_text().strip().replace("{RESULT}", result)
body = out.rstrip() + "\n" + SECRETS + "\n" + completion + "\n"
if route:
    inputs = route["inputs"]
    body += (
        "H2 managed routing (supersedes any repository, input, output or result path above): "
        f"your source is the managed {route['role']} worktree {route['source']} (generation {route['generation']}, "
        f"pinned SHA {route['sha']}); it is your terminal's cwd. Read product code and selected inputs only there"
        + (" — it is read-only; write nothing inside it" if route["role"] != "implementor" else "")
        + f". Selected inputs: required {inputs['required']}, optional {inputs['optional']}, external {inputs['external']}. "
        f"Your request is {route['request']}; write your completion ONLY to {route['result']}. Its FIRST line is the status word "
        f"as above, and the next three lines are exactly `role: {route['role']}`, `generation: {route['generation']}`, "
        f"`dispatch_id: {route['dispatch_id']}`. Run database-touching commands only through "
        f"`{R}/tools/dbtest_lock.sh --managed {route['role']} -- <command>` (it uses your role's own database binding "
        f"{route['credential_env']} via the managed run wrapper; run outputs land under the generation's runs/ directory "
        "and are printed by the wrapper). Never print or use database variable values."
        + (" The selected inputs listed above are only the files that happen to be present in your worktree: they do NOT restrict the task. "
           "Every input path that the ticket body above names (for example files staged under OUT/inputs/, the harness lens, template and "
           "catalog files, the spec) is authorized; this note changes only your source worktree, pinned SHA, output directory, result path, "
           "identity lines and database wrapper.\n" if route["role"] != "implementor" else "\n"))
    if route["role"] == "implementor":
        # The writer worktree sits on the product branch, which never receives the coordinator's harness updates
        # (lessons merged after each ticket, catalog rows). Point the Implementor at the control checkout copies.
        body += (
            "Harness files (supersede any relative path above): read your lessons and the edge-case catalog ONLY from the control "
            f"checkout, read-only: {R}/harness/playbook/implementor.jsonl and "
            f"{R}/harness/edge-case-catalog.md. The copies in your worktree are older and miss lessons and "
            "catalog rows added after your branch last received them. Read every active lesson before you start and cite the ones you apply.\n")
    Path(route["request"]).parent.mkdir(parents=True, exist_ok=False)
    Path(route["request"]).write_text(body)
    (R / "tools/tickets" / f"{args[1]}.route.json").write_text(json.dumps(route, indent=1) + "\n")
if writer2:
    body += (
        "Second writer (supersedes any repository, branch, database wrapper or result path above): you are `implementor2`. "
        f"Your worktree is {WRITER2_TREE}, on the branch `{WRITER2_BRANCH}`; it is your terminal's cwd. It is not a managed worktree. "
        "Start: git status must be clean, then git merge --ff-only coord/pilot-roadmap. If one of them fails, return QUESTION. "
        "Run each database command only through "
        f"`.scratch/pilot-roadmap/tools/dbtest_lock.sh --env-db {WRITER2_DB} -- COMMAND`. Never print or use database variable values. "
        f"Write your result only to {result}, in the control checkout. Its first line is DONE, QUESTION, BLOCKED or SPEC CONFLICT: <ID>. "
        "The coordinator merges your branch into coord. Do not push and do not merge it yourself. "
        "Another writer works at the same time: you must NOT touch files that the other writer's ticket names. "
        "If you need one of them, return QUESTION.\n")
dest.write_text(body); print(dest)
