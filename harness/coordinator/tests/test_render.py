"""render.py --writer2: the real script in a copy of the tools tree, so no ticket of the repository is written."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HARNESS / "coordinator"))
import settings  # noqa: E402


class Writer2(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "state/tickets").mkdir(parents=True)
        (self.root / "coordinator").mkdir()
        (self.root / "templates").mkdir(parents=True)
        for name in ("config.json", "coordinator/render.py", "coordinator/route.py", "coordinator/second_writer.py", "coordinator/settings.py", "templates/COMPLETION.md"):
            shutil.copy(HARNESS / name, self.root / name)
        self.body = self.root / "body.txt"
        self.body.write_text("Build {T}.\n")

    def render(self, *args):
        return subprocess.run([sys.executable, str(self.root / "coordinator/render.py"), *args], capture_output=True, text=True, timeout=20)  # noqa: S603

    def ticket(self, *args):
        out = self.render(*args)
        self.assertEqual(out.returncode, 0, out.stderr)
        return (self.root / "state/tickets/T9-impl.txt").read_text()

    def test_the_ticket_ends_with_the_fixed_note(self):
        text = self.ticket("--writer2", f"--body={self.body}", "T9-impl", "T=T9")
        result = f"{self.root}/state/dispatch/T9-impl.result.md"
        note = text.splitlines()[-1]
        self.assertTrue(note.startswith("Second writer"))
        for phrase in (settings.value("writer2_tree"), f"`{settings.value('writer2_branch')}`",
                       f"Start: git status must be clean, then git merge --ff-only {settings.value('coordinator_branch')}",
                       f"`{self.root}/coordinator/dbtest_lock.sh --env-db HARNESS_IMPLEMENTOR2_DB -- COMMAND`", result,
                       "DONE, QUESTION, BLOCKED or SPEC CONFLICT", "The coordinator merges your branch",
                       "must NOT touch files that the other writer's ticket names"):
            self.assertIn(phrase, note)
        # Both places of the ticket name one result file, and the dispatcher's marker is there.
        self.assertEqual(text.count(result), 2)
        self.assertIn("Completion protocol (herdr", text)
        self.assertNotIn("--managed", text)
        self.assertNotIn("Managed routing", text)
        self.assertFalse((self.root / "state/tickets/T9-impl.route.json").exists())

    def test_the_option_can_stand_after_the_names(self):
        first = self.ticket("--writer2", f"--body={self.body}", "T9-impl", "T=T9")
        self.assertEqual(self.ticket(f"--body={self.body}", "T9-impl", "T=T9", "--writer2"), first)

    def test_a_ticket_without_the_option_is_unchanged(self):
        text = self.ticket(f"--body={self.body}", "T9-impl", "T=T9")
        self.assertIn("write harness/state/dispatch/T9-impl.result.md whose FIRST line", text)
        self.assertNotIn("Second writer", text)
        self.assertNotIn(settings.value("writer2_tree"), text)

    def test_the_option_and_a_route_exclude_each_other_and_write_nothing(self):
        for args in (("--writer2", "--route", "implementor:T9"), ("--route", "implementor:T9", "--writer2")):
            out = self.render(*args, f"--body={self.body}", "T9-impl", "T=T9")
            self.assertEqual(out.returncode, 1)
            self.assertIn("exclude each other", out.stderr)
        self.assertEqual(list((self.root / "state/tickets").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
