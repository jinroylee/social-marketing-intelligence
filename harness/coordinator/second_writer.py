#!/usr/bin/env python3
"""The second writer `implementor2` is optional: its constants and its terminal record, for agents.py, preflight.py, render.py and dispatch.sh.

Usage: python3 harness/coordinator/second_writer.py ROLE   prints the terminal handle of ROLE.

The record of `implementor2` ({"handle", "where", "agent"}) is in harness/state/roles-writer2.json and never in harness/state/roles.json:
the managed tool (harness/tools/role_worktrees/model.py) refuses a roles.json with a sixth terminal, and all managed roles stop.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import settings  # noqa: E402

ROLE = "implementor2"
TREE = settings.value("writer2_tree")
BRANCH = settings.value("writer2_branch")
DATABASE = "HARNESS_IMPLEMENTOR2_DB"
STATE = settings.STATE
KEYS = {"handle", "where", "agent"}


def roles_file(role: str, state: Path = STATE) -> Path:
    """The one file that holds the terminal record of `role`."""
    return state / ("roles-writer2.json" if role == ROLE else "roles.json")


def record(state: Path = STATE) -> dict:
    """Return `{"implementor2": {...}}`, or `{}` when the file is absent. Raise ValueError for another content."""
    path = roles_file(ROLE, state)
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    entry = data.get(ROLE) if isinstance(data, dict) and set(data) == {ROLE} else None
    if not isinstance(entry, dict) or set(entry) != KEYS or not all(isinstance(v, str) and v for v in entry.values()):
        raise ValueError(f"{path.name} must hold one entry {ROLE} with the texts handle, where and agent")
    return data


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        sys.exit("usage: second_writer.py ROLE")
    roles = record() if argv[0] == ROLE else json.loads(roles_file(argv[0]).read_text())
    if not isinstance(roles.get(argv[0]), dict):
        sys.exit(f"no terminal record of {argv[0]} in {roles_file(argv[0]).name}")
    print(roles[argv[0]]["handle"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
