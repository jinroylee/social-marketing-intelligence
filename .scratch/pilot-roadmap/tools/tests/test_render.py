"""render.py --writer2: the real script in a copy of the tools tree, so no ticket of the repository is written."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PILOT = Path(__file__).resolve().parents[2]


class Writer2(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "tools/tickets").mkdir(parents=True)
        (self.root / "harness/templates").mkdir(parents=True)
        for name in ("tools/render.py", "tools/route.py", "tools/second_writer.py", "harness/templates/COMPLETION.md"):
            shutil.copy(PILOT / name, self.root / name)
        self.body = self.root / "body.txt"
        self.body.write_text("Build {T}.\n")

    def render(self, *args):
        return subprocess.run([sys.executable, str(self.root / "tools/render.py"), *args], capture_output=True, text=True, timeout=20)  # noqa: S603

    def ticket(self, *args):
        out = self.render(*args)
        self.assertEqual(out.returncode, 0, out.stderr)
        return (self.root / "tools/tickets/T9-impl.txt").read_text()

    def test_the_ticket_ends_with_the_fixed_note(self):
        text = self.ticket("--writer2", f"--body={self.body}", "T9-impl", "T=T9")
        result = f"{self.root}/dispatch/T9-impl.result.md"
        note = text.splitlines()[-1]
        self.assertTrue(note.startswith("Second writer"))
        for phrase in ("/Users/makinarocks/smi-b", "`integration/pilot-roadmap-b`",
                       "Start: git status must be clean, then git merge --ff-only coord/pilot-roadmap",
                       "`.scratch/pilot-roadmap/tools/dbtest_lock.sh --env-db H2_IMPLEMENTOR2_DB -- COMMAND`", result,
                       "DONE, QUESTION, BLOCKED or SPEC CONFLICT", "The coordinator merges your branch into coord",
                       "must NOT touch files that the other writer's ticket names"):
            self.assertIn(phrase, note)
        # Both places of the ticket name one result file, and the dispatcher's marker is there.
        self.assertEqual(text.count(result), 2)
        self.assertIn("Completion protocol (herdr", text)
        self.assertNotIn("--managed", text)
        self.assertNotIn("H2 managed routing", text)
        self.assertFalse((self.root / "tools/tickets/T9-impl.route.json").exists())

    def test_the_option_can_stand_after_the_names(self):
        first = self.ticket("--writer2", f"--body={self.body}", "T9-impl", "T=T9")
        self.assertEqual(self.ticket(f"--body={self.body}", "T9-impl", "T=T9", "--writer2"), first)

    def test_a_ticket_without_the_option_is_unchanged(self):
        text = self.ticket(f"--body={self.body}", "T9-impl", "T=T9")
        self.assertIn("write .scratch/pilot-roadmap/dispatch/T9-impl.result.md whose FIRST line", text)
        self.assertNotIn("Second writer", text)
        self.assertNotIn("smi-b", text)

    def test_the_option_and_a_route_exclude_each_other_and_write_nothing(self):
        for args in (("--writer2", "--route", "implementor:T9"), ("--route", "implementor:T9", "--writer2")):
            out = self.render(*args, f"--body={self.body}", "T9-impl", "T=T9")
            self.assertEqual(out.returncode, 1)
            self.assertIn("exclude each other", out.stderr)
        self.assertEqual(list((self.root / "tools/tickets").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
