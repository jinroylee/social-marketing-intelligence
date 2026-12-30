"""dbtest_lock.sh --env-db: the real script with a fake env file under a temporary HOME. No database is used."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "dbtest_lock.sh"
FAKE = "host=127.0.0.1 port=1 dbname=fake2 user=u password=not-a-real-one"
ENV_FILE = f"""export HARNESS_IMPLEMENTOR_DB='dbname=first'
export HARNESS_REVIEW_DB='dbname=second'
HARNESS_VALIDATOR_DB='dbname=third'
export HARNESS_IMPLEMENTOR2_DB='{FAKE}'
export HARNESS_EMPTY_DB=''
export PGHOST=file-host
"""
DUMP = ("import json,os;print(json.dumps({'cwd':os.getcwd(),'env':{k:v for k,v in os.environ.items() "
        "if k.startswith(('PG','HARNESS_','SMI_')) or k=='KEPT'}}))")


class EnvDb(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)
        self.write(ENV_FILE)

    def write(self, text):
        path = self.home / ".config/smi/harness-db.env"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def call(self, *args, bash=("/bin/bash",), **extra):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.home), **extra}
        return subprocess.run([*bash, str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=self.home, timeout=20)  # noqa: S603

    def refused(self, *args, **kwargs):
        out = self.call(*args, **kwargs)
        self.assertEqual((out.returncode, out.stdout), (2, ""), args)
        self.assertEqual(len(out.stderr.splitlines()), 1, out.stderr)
        self.assertNotIn("password", out.stderr)
        self.assertNotIn("dbname", out.stderr)
        return out.stderr

    def test_only_the_command_gets_the_named_database(self):
        out = self.call("--env-db", "HARNESS_IMPLEMENTOR2_DB", "--", sys.executable, "-c", DUMP, KEPT="yes", PGPASSWORD="x", PGSERVICE="s",  # noqa: S106
                        SMI_DATABASE_URL="old", SMI_TEST_DATABASE_URL="old", HARNESS_OTHER_DB="old")
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        seen = json.loads(out.stdout)
        self.assertEqual(seen["env"], {"SMI_TEST_DATABASE_URL": FAKE, "PGPASSFILE": "/dev/null", "KEPT": "yes"})
        self.assertEqual(Path(seen["cwd"]).resolve(), self.home.resolve())

    def test_exit_code_and_arguments_reach_the_command_unchanged(self):
        out = self.call("--env-db", "HARNESS_IMPLEMENTOR2_DB", "--", sys.executable, "-c", "import sys;print(sys.argv[1:]);sys.exit(7)", "a b", "--", "$HOME")
        self.assertEqual((out.returncode, out.stdout, out.stderr), (7, "['a b', '--', '$HOME']\n", ""))

    def test_names_outside_the_rule_and_the_managed_names_are_refused(self):
        for name in ("HARNESS_IMPLEMENTOR_DB", "HARNESS_REVIEW_DB", "HARNESS_VALIDATOR_DB"):
            self.assertIn("managed role", self.refused("--env-db", name, "--", "true"))
        for name in ("", "HARNESS_DB", "HARNESS__DB", "HARNESS_implementor2_DB", "h2_IMPLEMENTOR2_DB", "HARNESS_IMPLEMENTOR2_DB ", "X_HARNESS_IMPLEMENTOR2_DB", "HARNESS_IMPLEMENTOR2_DBX",
                     "HARNESS_A-B_DB", "HARNESS_A\nHARNESS_B_DB", "HARNESS_$(id)_DB", "HARNESS_É_DB", "HOME", "SMI_DATABASE_URL"):
            for locale in ("C", "en_US.UTF-8"):
                self.assertIn("name is not", self.refused("--env-db", name, "--", "true", LC_ALL=locale))

    def test_a_missing_separator_or_command_is_refused(self):
        for args in ((), ("--",), ("true",), ("true", "--", "true")):
            self.assertIn("usage", self.refused("--env-db", "HARNESS_IMPLEMENTOR2_DB", *args))
        self.refused("--env-db")

    def test_an_unset_or_empty_variable_or_a_missing_file_is_refused(self):
        self.assertIn("HARNESS_EMPTY_DB is not set or is empty", self.refused("--env-db", "HARNESS_EMPTY_DB", "--", "true"))
        self.assertIn("HARNESS_ABSENT_DB is not set or is empty", self.refused("--env-db", "HARNESS_ABSENT_DB", "--", "true"))
        (self.home / ".config/smi/harness-db.env").unlink()
        self.refused("--env-db", "HARNESS_IMPLEMENTOR2_DB", "--", "true")

    def test_a_broken_file_and_a_trace_print_no_value(self):
        self.write(f"HARNESS_IMPLEMENTOR2_DB={FAKE}\necho {FAKE}\nif then {FAKE}\n")
        out = self.call("--env-db", "HARNESS_ABSENT_DB", "--", "true")
        self.assertEqual(out.returncode, 2)
        self.assertNotIn("password", out.stdout + out.stderr)
        self.write(ENV_FILE)
        out = self.call("--env-db", "HARNESS_IMPLEMENTOR2_DB", "--", "true", bash=("/bin/bash", "-xv"))
        self.assertEqual(out.returncode, 0)
        self.assertNotIn("not-a-real-one", out.stdout + out.stderr)

    def test_the_mode_neither_waits_for_nor_takes_the_global_lock(self):
        # The lock path is fixed in the script, so this test reads a copy with a lock that a live process holds.
        lock = self.home / "lock"
        lock.mkdir()
        (lock / "pid").write_text(str(os.getpid()))
        copy = self.home / "harness/coordinator/copy.sh"
        copy.parent.mkdir(parents=True)
        shutil.copy(SCRIPT.parent / "settings.py", copy.parent)
        shutil.copy(SCRIPT.parents[1] / "config.json", copy.parents[1])
        text = SCRIPT.read_text()
        self.assertEqual(text.count("LOCK=/tmp/smi-dbtest.lock"), 1)
        copy.write_text(text.replace("LOCK=/tmp/smi-dbtest.lock", f"LOCK={lock}"))
        env = {"PATH": os.environ["PATH"], "HOME": str(self.home)}
        out = subprocess.run(["/bin/bash", str(copy), "--env-db", "HARNESS_IMPLEMENTOR2_DB", "--", "echo", "ran"], capture_output=True, text=True, env=env, timeout=20)  # noqa: S603
        self.assertEqual((out.returncode, out.stdout), (0, "ran\n"))
        self.assertEqual((lock / "pid").read_text(), str(os.getpid()))
        # The mode without an option takes the lock, runs the command and releases the lock.
        (lock / "pid").unlink()
        lock.rmdir()
        out = subprocess.run(["/bin/bash", str(copy), "cat", str(lock / "pid")], capture_output=True, text=True, env=env, timeout=20)  # noqa: S603
        self.assertEqual(out.returncode, 0)
        self.assertTrue(out.stdout.strip().isdigit())
        self.assertFalse(lock.exists())


if __name__ == "__main__":
    unittest.main()
