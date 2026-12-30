#!/usr/bin/env python3
"""The paths and names of the harness, from harness/config.json. Every coordinator script reads them here.

Usage: python3 harness/coordinator/settings.py KEY   prints one value (used by the shell scripts).
A value that starts with ~ is a path in the home directory. The runtime files are in harness/state/, which git ignores.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]
REPO = HARNESS.parent
STATE = HARNESS / "state"
CONFIG = json.loads((HARNESS / "config.json").read_text())


def value(key: str) -> str:
    text = CONFIG[key]
    return str(Path(text).expanduser()) if text.startswith("~") else text


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CONFIG:
        sys.exit(f"usage: settings.py KEY, one of {', '.join(CONFIG)}")
    print(value(sys.argv[1]))
