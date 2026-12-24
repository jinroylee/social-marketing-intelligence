#!/usr/bin/env python3
"""The second writer `implementor2` (X1): its constants and its terminal record, for agents.py, preflight.py, render.py and dispatch.sh.

Usage: python3 .scratch/pilot-roadmap/tools/second_writer.py ROLE   prints the terminal handle of ROLE.

The record of `implementor2` ({"handle", "where", "agent"}) is in harness/roles-writer2.json and never in harness/roles.json:
the managed tool (tools/role_worktrees/model.py) refuses a roles.json with a sixth terminal, and all managed roles stop.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROLE = "implementor2"
TREE = "/Users/makinarocks/smi-b"
BRANCH = "integration/pilot-roadmap-b"
DATABASE = "H2_IMPLEMENTOR2_DB"
HARNESS = Path(__file__).resolve().parents[1] / "harness"
KEYS = {"handle", "where", "agent"}


def roles_file(role: str, harness: Path = HARNESS) -> Path:
    """The one file that holds the terminal record of `role`."""
    return harness / ("roles-writer2.json" if role == ROLE else "roles.json")


def record(harness: Path = HARNESS) -> dict:
    """Return `{"implementor2": {...}}`, or `{}` when the file is absent. Raise ValueError for another content."""
    path = roles_file(ROLE, harness)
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
