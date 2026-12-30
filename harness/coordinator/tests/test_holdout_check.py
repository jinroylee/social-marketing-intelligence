"""holdout_check.py on JUnit reports in the shape that pytest 8 writes (copied from real `--junitxml` runs)."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import holdout_check  # noqa: E402

HEAD = '<?xml version="1.0" encoding="utf-8"?>'


def suite(errors=0, failures=0, skipped=0, tests=0, cases=""):
    return (f'<testsuite name="pytest" errors="{errors}" failures="{failures}" skipped="{skipped}" tests="{tests}" '
            f'time="0.015" timestamp="2026-12-02T17:36:55+09:00" hostname="h">{cases}</testsuite>')


def report(*suites):
    return HEAD + '<testsuites name="pytest tests">' + "".join(suites) + "</testsuites>"


OK = '<testcase classname="test_a" name="test_ok" time="0.000" />'
FAIL = '<testcase classname="test_a" name="test_fail" time="0.000"><failure message="assert 1 == 2">def test_fail(): ...</failure></testcase>'
SKIP = '<testcase classname="test_a" name="test_skip" time="0.000"><skipped type="pytest.skip" message="x">x</skipped></testcase>'
SETUP = ('<testcase classname="test_a" name="test_setup" time="0.000"><error message="failed on setup with &quot;RuntimeError: '
         'fixture setup broke&quot;">@pytest.fixture\ndef broken(): ...</error></testcase>')
COLLECT = ('<testcase classname="" name="test_b" time="0.000"><error message="collection failure">ImportError while importing '
           "test module\nModuleNotFoundError: No module named 'not_a_module_xyz'</error></testcase>")


class HoldoutCheck(unittest.TestCase):
    def run_tool(self, content, ticket="S12"):
        path = Path(tempfile.mkdtemp()) / "gate-r1.xml"
        if content is not None:
            path.write_text(content)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = holdout_check.main([str(path), "--ticket", ticket])
        return code, out.getvalue().splitlines()

    def test_all_pass(self):
        code, lines = self.run_tool(report(suite(tests=2, cases=OK + OK)))
        self.assertEqual(code, 0)
        self.assertEqual(lines[0].split(",")[0], "holdout check: ticket S12")
        self.assertEqual(lines[1:5], ["tests    2", "failures 0", "errors   0", "skipped  0"])
        self.assertEqual(lines[5], "PASS: no setup, fixture or collection error.")

    def test_failures_only_exit_0_and_need_a_classification(self):
        code, lines = self.run_tool(report(suite(failures=1, skipped=1, tests=3, cases=OK + FAIL + SKIP)))
        self.assertEqual(code, 0)
        self.assertEqual(lines[2], "failures 1")
        self.assertEqual(lines[4], "skipped  1")
        self.assertIn("1 failures need a classification", lines[5])

    def test_setup_error_in_a_fixture_holds(self):
        code, lines = self.run_tool(report(suite(errors=1, failures=1, tests=3, cases=OK + FAIL + SETUP)))
        self.assertEqual(code, 1)
        self.assertEqual(lines[3], "errors   1")
        self.assertTrue(lines[5].startswith("HOLD: 1 setup, fixture or collection error(s)"))
        self.assertEqual(lines[6], '  error test_a.test_setup: failed on setup with "RuntimeError: fixture setup broke"')

    def test_collection_error_holds(self):
        code, lines = self.run_tool(report(suite(errors=1, tests=1, cases=COLLECT)))
        self.assertEqual(code, 1)
        self.assertEqual(lines[-1], "  error test_b: collection failure")

    def test_missing_file_holds(self):
        code, lines = self.run_tool(None)
        self.assertEqual(code, 1)
        self.assertIn("is missing. Run the holdout with --junitxml=", lines[1])

    def test_empty_file_holds(self):
        code, lines = self.run_tool("")
        self.assertEqual(code, 1)
        self.assertIn("is empty", lines[1])

    def test_malformed_xml_holds(self):
        code, lines = self.run_tool(HEAD + '<testsuites><testsuite errors="0" tests="1">')
        self.assertEqual(code, 1)
        self.assertIn("is not valid JUnit XML", lines[1])

    def test_zero_tests_holds(self):
        code, lines = self.run_tool(report(suite(tests=0)))
        self.assertEqual(code, 1)
        self.assertEqual(lines[1], "tests    0")
        self.assertIn("zero tests", lines[-1])

    def test_root_testsuites_with_two_suites_only_the_second_has_errors(self):
        code, lines = self.run_tool(report(suite(tests=2, cases=OK + OK), suite(errors=1, tests=2, cases=OK + SETUP)))
        self.assertEqual(code, 1)
        self.assertEqual(lines[1:5], ["tests    4", "failures 0", "errors   1", "skipped  0"])
        self.assertIn("test_a.test_setup", lines[-1])

    def test_single_root_testsuite_is_read(self):
        code, lines = self.run_tool(HEAD + suite(errors=1, tests=1, cases=COLLECT))
        self.assertEqual((code, lines[3]), (1, "errors   1"))

    def test_error_element_counts_even_when_the_attribute_says_zero(self):
        code, lines = self.run_tool(report(suite(errors=0, tests=2, cases=OK + SETUP)))
        self.assertEqual((code, lines[3]), (1, "errors   1"))

    def test_message_is_one_line_at_most_200_characters_and_hides_environment_values(self):
        secret = "s3cr3t-value-for-test"
        case = (f'<testcase classname="t" name="x"><error>dsn=postgres://u:{secret}@h/db {"y" * 300}\nsecond line'
                "</error></testcase>")
        with mock.patch.dict(os.environ, {"SMI_TEST_FAKE_SECRET": secret}):
            code, lines = self.run_tool(report(suite(errors=1, tests=1, cases=case)))
        self.assertEqual(code, 1)
        self.assertNotIn(secret, "\n".join(lines))
        self.assertIn("<redacted>", lines[-1])
        self.assertTrue(lines[-1].startswith("  error t.x: dsn=postgres://u:<redacted>@h/db yyy"))
        self.assertEqual(len(lines[-1]), len("  error t.x: ") + 200)
        self.assertNotIn("second line", "\n".join(lines))

    def test_cli_exit_codes_and_help_names_the_saved_path(self):
        path = Path(tempfile.mkdtemp()) / "gate-r1.xml"
        path.write_text(report(suite(tests=1, cases=OK)))
        tool = str(TOOLS / "holdout_check.py")
        self.assertEqual(subprocess.run([sys.executable, tool, str(path)], capture_output=True).returncode, 0)
        self.assertEqual(subprocess.run([sys.executable, tool, str(path) + ".gone"], capture_output=True).returncode, 1)
        helptext = subprocess.run([sys.executable, tool, "--help"], capture_output=True, text=True).stdout
        self.assertIn("<holdout directory of config.json>/<T>/gate-<round>.xml", helptext)


if __name__ == "__main__":
    unittest.main()
