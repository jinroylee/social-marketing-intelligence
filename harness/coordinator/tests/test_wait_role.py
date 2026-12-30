"""wait_role.sh against a fake herdr CLI. No live terminal is read and no key is sent."""

import os
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "wait_role.sh"
FAKE = """#!/bin/bash
case "$1" in
  get) printf '{"status":"%s"}' "$(cat "$FAKE_DIR/status")";;
  read) cat "$FAKE_DIR/pane";;
esac
"""


class WaitRole(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "herdr").write_text(FAKE)
        (self.tmp / "herdr").chmod(0o755)
        self.gen = self.tmp / "home/smi-harness-trees/outputs/implementor/gen1"
        self.result = self.gen / "dispatches/t1/result.md"
        self.result.parent.mkdir(parents=True)
        self.set("idle", "❯ \n")

    def set(self, status, pane):
        (self.tmp / "status").write_text(status)
        (self.tmp / "pane").write_text(pane)

    def start(self, noresult_sec="3", stall="25"):
        env = dict(os.environ, HERDR=str(self.tmp / "herdr"), FAKE_DIR=str(self.tmp), HOME=str(self.tmp / "home"),
                   WAIT_ROLE_POLL="1", WAIT_ROLE_SETTLE="0", WAIT_ROLE_NORESULT_SEC=noresult_sec)
        return subprocess.Popen(["bash", str(SCRIPT), "t9", str(self.result), stall], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def finish(self, proc, timeout=20):
        out, _ = proc.communicate(timeout=timeout)
        return proc.returncode, out

    def grow(self, log, seconds):
        log.parent.mkdir(parents=True, exist_ok=True)
        end = time.time() + seconds
        while time.time() < end:
            with log.open("a") as f:
                f.write(".")
            time.sleep(0.5)

    def test_result_file_exits_0_as_before(self):
        self.result.write_text("DONE\n")
        code, out = self.finish(self.start())
        self.assertEqual(code, 0)
        self.assertIn("RESULT at", out)
        self.assertIn("DONE", out)

    def test_idle_without_result_exits_5_with_a_clear_message(self):
        code, out = self.finish(self.start())
        self.assertEqual(code, 5)
        self.assertIn("ENDED WITHOUT RESULT", out)
        self.assertIn("herdr status idle", out)

    def test_error_and_done_also_count_as_an_ended_turn(self):
        for status in ("error", "done"):
            self.set(status, "some output\n")
            code, out = self.finish(self.start())
            self.assertEqual(code, 5, status)
            self.assertIn(f"herdr status {status}", out)

    def test_another_roles_growing_run_log_does_not_hide_an_ended_turn(self):
        other = self.tmp / "home/smi-harness-trees/outputs/validator/gen2/runs/r1/stdout.log"
        t = threading.Thread(target=self.grow, args=(other, 12)); t.start()
        started = time.time()
        code, out = self.finish(self.start())
        elapsed = time.time() - started
        t.join()
        self.assertEqual(code, 5)
        self.assertLess(elapsed, 8)

    def test_own_generation_run_log_growth_delays_exit_5_until_it_stops(self):
        own = self.gen / "runs/r1/stdout.log"
        own.parent.mkdir(parents=True)
        own.write_text("")
        t = threading.Thread(target=self.grow, args=(own, 6)); t.start()
        started = time.time()
        code, out = self.finish(self.start())
        elapsed = time.time() - started
        t.join()
        self.assertEqual(code, 5)
        self.assertGreaterEqual(elapsed, 7)

    def test_working_terminal_never_exits_5(self):
        self.set("working", "Working (esc to interrupt)\n")
        proc = self.start(noresult_sec="1")
        time.sleep(4)
        self.assertIsNone(proc.poll())
        self.result.write_text("DONE\n")
        code, _ = self.finish(proc)
        self.assertEqual(code, 0)

    def test_openai_content_notice_exits_6(self):
        self.set("idle", "• Reviewing candidates\n⚠ This content can't be shown. Try again.\n› \n")
        code, out = self.finish(self.start(noresult_sec="600"))
        self.assertEqual(code, 6)
        self.assertIn("CONTENT NOTICE", out)

    def test_claude_usage_limit_texts_exit_7(self):
        for text in ("You've hit your 5-hour limit · resets 4pm", "You've reached your weekly limit",
                     "Claude usage limit reached. Your limit will reset at 9pm", "You've hit your usage limit. Try again at 3:05 PM."):
            self.set("idle", f"⎿ {text}\n❯ \n")
            code, out = self.finish(self.start(noresult_sec="600"))
            self.assertEqual(code, 7, text)
            self.assertIn("USAGE LIMIT", out)

    def test_limit_text_while_working_or_above_the_last_15_lines_is_ignored(self):
        self.set("working", "the report mentions a weekly limit\nWorking (esc to interrupt)\n")
        proc = self.start(noresult_sec="600")
        time.sleep(3)
        self.assertIsNone(proc.poll())
        proc.kill(); proc.communicate()
        self.set("idle", "old text: hit your 5-hour limit\n" + "".join(f"line {i}\n" for i in range(20)) + "❯ \n")
        code, out = self.finish(self.start(noresult_sec="2"))
        self.assertEqual(code, 5)

    def test_blocked_still_exits_2(self):
        self.set("blocked", "Allow this command? (y/n)\n")
        code, out = self.finish(self.start(noresult_sec="600"))
        self.assertEqual(code, 2)
        self.assertIn("BLOCKED", out)

    def test_default_noresult_is_10_minutes(self):
        text = SCRIPT.read_text()
        self.assertIn("NORESULT=${4:-10}", text)
        self.assertIn("WAIT_ROLE_NORESULT_SEC:-$(( NORESULT * 60 ))", text)


if __name__ == "__main__":
    unittest.main()
