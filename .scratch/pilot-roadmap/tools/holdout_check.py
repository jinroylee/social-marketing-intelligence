#!/usr/bin/env python3
"""Holdout self-check before the gate classification (D1 fix 4). Standard library only.

Usage: python3 .scratch/pilot-roadmap/tools/holdout_check.py JUNIT_XML [--ticket T]
  JUNIT_XML: the pytest JUnit report of the holdout run (`pytest --junitxml=PATH`). The saved path is
             ~/smi-h2-holdout-reserved/<T>/gate-<round>.xml (for example ~/smi-h2-holdout-reserved/S12/gate-r1.xml).
Prints the ticket and the file, one line each for tests, failures, errors and skipped, then the verdict, then each error test case with the
first line of its message (at most 200 characters; values of environment variables are replaced by <redacted>).
Exit 0 = PASS: the file has at least one test and no error. Failures do not hold: they need a classification
         (product defect, contract gap or holdout defect).
Exit 1 = HOLD: a setup, fixture or collection error, a missing or empty file, XML that cannot be parsed, or zero tests.
         Fix the holdout tests or their setup before the gate.
"""

from __future__ import annotations

import argparse
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

COUNTS = ("tests", "failures", "errors", "skipped")


def _int(element: ET.Element, name: str) -> int:
    try:
        return int(element.get(name, "0"))
    except ValueError:
        return 0


def _redact(text: str) -> str:
    for value in os.environ.values():
        if len(value) >= 4 and value in text:
            text = text.replace(value, "<redacted>")
    return text


def summarize(root: ET.Element) -> tuple[dict[str, int], list[str]]:
    """Counts summed over every testsuite element (the root itself when it is the only suite), and the error cases."""
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite")) or [root]
    counts = {name: sum(_int(s, name) for s in suites) for name in COUNTS}
    cases = []
    for case in root.iter("testcase"):
        error = case.find("error")
        if error is not None:
            name = ".".join(p for p in (case.get("classname"), case.get("name")) if p) or "<unnamed>"
            message = (error.get("message") or error.text or "").strip().splitlines()
            cases.append(f"{_redact(name)}: {_redact(message[0] if message else '')[:200]}")
    counts["errors"] = max(counts["errors"], len(cases))
    return counts, cases


def check(path: Path) -> tuple[int, list[str]]:
    if not path.is_file():
        return 1, [f"HOLD: {path} is missing. Run the holdout with --junitxml={path}."]
    if path.stat().st_size == 0:
        return 1, [f"HOLD: {path} is empty. The holdout run did not finish."]
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return 1, [f"HOLD: {path} is not valid JUnit XML ({exc})."]
    counts, cases = summarize(root)
    lines = [f"{name:9}{counts[name]}" for name in COUNTS]
    if counts["tests"] == 0:
        return 1, lines + ["HOLD: the report has zero tests. Collection found nothing to run."]
    if counts["errors"]:
        return 1, lines + [f"HOLD: {counts['errors']} setup, fixture or collection error(s). Fix the holdout tests before the gate."] \
            + [f"  error {c}" for c in cases]
    verdict = "PASS: no setup, fixture or collection error"
    if counts["failures"]:
        verdict += f"; {counts['failures']} failures need a classification"
    return 0, lines + [verdict + "."]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("junit_xml", type=Path)
    p.add_argument("--ticket", help="ticket ID, printed in the first line")
    a = p.parse_args(argv)
    code, lines = check(a.junit_xml)
    print(f"holdout check: ticket {a.ticket or '-'}, file {a.junit_xml}")
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
