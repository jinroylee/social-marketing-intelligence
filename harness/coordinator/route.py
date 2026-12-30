#!/usr/bin/env python3
"""Managed routing for coordinator callers.

Usage: python3 harness/coordinator/route.py <roles-key> <dispatch_id>
  roles-key: implementor | review_lead | validator (roles.json keys; review_lead -> tool role "review")
Prints the exact handoff JSON from harness.harness.tools.role_worktrees.routing.handoff for the role's current ready
generation (request.txt/result.md paths, pinned source, inputs, binding names). Exit 1 if the role is not
managed/ready. Reads only non-secret status; never touches credentials.
Also importable: route(key, dispatch_id) -> dict | None, MANAGED (roles-key -> tool role), LAYOUT.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import settings  # noqa: E402

REPO = settings.REPO
LAYOUT = Path(settings.value("layout"))
MANAGED = {"implementor": "implementor", "review_lead": "review", "validator": "validator"}
_HANDOFF = ("import json,sys;from harness.tools.role_worktrees.routing import handoff;"
            "print(json.dumps(handoff(json.loads(sys.stdin.read()),sys.argv[1])))")


def status(key: str) -> dict:
    out = subprocess.run(["uv", "run", "--locked", "python", "harness/tools/manage_role_worktrees.py", "status",
                          "--layout", str(LAYOUT), "--role", MANAGED[key]],
                         cwd=REPO, capture_output=True, text=True, timeout=120)
    return json.loads(out.stdout or "{}")


def route(key: str, dispatch_id: str) -> dict | None:
    if key not in MANAGED or not (LAYOUT / "layout.json").exists():
        return None
    st = status(key)
    if not st.get("ready"):
        return None
    out = subprocess.run(["uv", "run", "--locked", "python", "-c", _HANDOFF, dispatch_id], cwd=REPO,
                         input=json.dumps(st), capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        return None
    r = json.loads(out.stdout)
    r["sha"] = st["sha"]
    return r


def matches(r: dict, result_text: str) -> bool:
    """Completion identity: result.md must carry `role:`, `generation:` and `dispatch_id:` lines equal to the route."""
    seen = {}
    for line in result_text.splitlines()[:12]:
        k, _, v = line.partition(":")
        if k.strip() in ("role", "generation", "dispatch_id"):
            seen[k.strip()] = v.strip()
    return all(seen.get(k) == r[k] for k in ("role", "generation", "dispatch_id"))


if __name__ == "__main__":
    r = route(sys.argv[1], sys.argv[2])
    if r is None:
        print("not managed or not ready", file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps(r, indent=1))
