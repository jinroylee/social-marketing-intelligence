"""second_writer.py and the handle line of dispatch.sh, on copies in a temporary repository. No terminal is used."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import second_writer  # noqa: E402

ENTRY = {"handle": "t9z", "where": "smi / Implementor 2", "agent": "claude"}


class Record(unittest.TestCase):
    def setUp(self):
        self.harness = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.harness)

    def test_an_absent_file_and_a_valid_file(self):
        self.assertEqual(second_writer.record(self.harness), {})
        (self.harness / "roles-writer2.json").write_text(json.dumps({"implementor2": ENTRY}))
        self.assertEqual(second_writer.record(self.harness), {"implementor2": ENTRY})

    def test_another_content_is_refused(self):
        for data in ([], {}, {"implementor2": None}, {"implementor2": {**ENTRY, "x": "y"}}, {"implementor2": {**ENTRY, "handle": ""}}, {"implementor2": {**ENTRY, "handle": None}},
                     {"implementor2": ENTRY, "implementor": ENTRY}, {"implementor": ENTRY}):
            (self.harness / "roles-writer2.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                second_writer.record(self.harness)
        (self.harness / "roles-writer2.json").write_text("{")
        with self.assertRaises(ValueError):
            second_writer.record(self.harness)


class Dispatch(unittest.TestCase):
    """The real dispatch.sh with only its repository path changed, a passing preflight and a recording herdr wrapper."""

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.repo)
        self.pilot = self.repo / ".scratch/pilot-roadmap"
        (self.pilot / "tools/tickets").mkdir(parents=True)
        (self.pilot / "harness").mkdir()
        text = (TOOLS / "dispatch.sh").read_text()
        old = "REPO=/Users/makinarocks/workspace/personal/social-marketing-intelligence\n"
        self.assertEqual(text.count(old), 1)
        (self.pilot / "tools/dispatch.sh").write_text(text.replace(old, f"REPO={self.repo}\n"))
        shutil.copy(TOOLS / "second_writer.py", self.pilot / "tools")
        (self.pilot / "tools/preflight.py").write_text("")
        (self.pilot / "tools/hc.sh").write_text(f'#!/bin/bash\nprintf "%s\\n" "$@" > {self.repo}/sent\n')
        (self.pilot / "tools/hc.sh").chmod(0o755)
        (self.pilot / "harness/roles.json").write_text(json.dumps({"_note": "x", "implementor": {**ENTRY, "handle": "t3x"}}))
        self.ticket = ".scratch/pilot-roadmap/tools/tickets/T9.txt"
        (self.repo / self.ticket).write_text("Completion protocol (herdr\n")

    def dispatch(self, role):
        return subprocess.run(["/bin/bash", str(self.pilot / "tools/dispatch.sh"), role, self.ticket, "plan"], capture_output=True, text=True, timeout=20)  # noqa: S603

    def test_each_writer_gets_the_ticket_in_its_own_terminal(self):
        (self.pilot / "harness/roles-writer2.json").write_text(json.dumps({"implementor2": ENTRY}))
        for role, handle in (("implementor", "t3x"), ("implementor2", "t9z")):
            out = self.dispatch(role)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual((self.repo / "sent").read_text().splitlines()[:2], ["send", handle])
            self.assertIn(f"result={self.pilot}/dispatch/T9.result.md", out.stdout)

    def test_a_missing_record_sends_nothing(self):
        for role in ("implementor2", "validator", "_note"):
            out = self.dispatch(role)
            self.assertNotEqual(out.returncode, 0)
            self.assertIn("no terminal record", out.stderr)
        self.assertFalse((self.repo / "sent").exists())


if __name__ == "__main__":
    unittest.main()
