"""agents.py: route retargeting after a respawn and the read-only post-reboot checks. Fake files and fake commands only."""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import agents  # noqa: E402


def route(tmp, name, handle, done):
    result = tmp / f"{name}-result.md"
    if done:
        result.write_text("DONE\n")
    data = {"schema_version": 1, "role": "implementor", "dispatch_id": name, "result": str(result),
            "terminal": {"agent": "claude", "handle": handle, "where": "smi / Implementor"}}
    path = tmp / "tickets" / f"{name}.route.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n")
    return path


class Respawn(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.open_old = route(self.tmp, "T-fix", "t3x", done=False)
        self.closed_old = route(self.tmp, "T-plan", "t3x", done=True)
        self.open_other = route(self.tmp, "U-fix", "t4g", done=False)
        self.before = {p: p.read_text() for p in (self.closed_old, self.open_other)}

    def test_only_open_routes_with_the_old_terminal_change(self):
        changed = agents.retarget_routes("t3x", "t50", self.tmp / "tickets")
        self.assertEqual(changed, [self.open_old])
        self.assertEqual(json.loads(self.open_old.read_text())["terminal"],
                         {"agent": "claude", "handle": "t50", "where": "smi / Implementor"})
        for p, text in self.before.items():
            self.assertEqual(p.read_text(), text)

    def test_no_old_handle_changes_nothing(self):
        self.assertEqual(agents.retarget_routes(None, "t50", self.tmp / "tickets"), [])

    def test_followup_prints_the_exact_commit_command_and_does_not_commit(self):
        with mock.patch.object(agents.subprocess, "run") as run:
            lines = agents.respawn_followup("implementor", "t3x", "t50", self.tmp / "tickets")
        run.assert_not_called()
        self.assertIn("1 open route file(s) now name t50 instead of t3x", lines[0])
        self.assertIn(f"git -C '{agents.REPO}' add '.scratch/pilot-roadmap/harness/roles.json' '{self.open_old}'", lines[1])
        self.assertIn("commit -m 'chore(scratch): roles.json implementor handle t50 after respawn'", lines[1])

    def test_ensure_role_prints_the_followup_after_writing_roles_json(self):
        roles = {"implementor": {"handle": "t3x", "where": "smi / Implementor", "agent": "claude"}}
        pilot = self.tmp / "pilot"
        (pilot / "harness").mkdir(parents=True)
        (pilot / "harness/roles.json").write_text(json.dumps(roles))
        launch = self.tmp / "launch"
        launch.mkdir()
        (launch / "ri").write_text(f"cd {self.tmp}\nclaude\n")
        out = io.StringIO()
        with mock.patch.multiple(agents, PILOT=pilot, LAUNCH=launch, TICKETS=self.tmp / "tickets",
                                 herdr_terminals=lambda: [], role_terminal=lambda r: None, make_tab=lambda r, a: True,
                                 wait_banner=lambda a, e: "Opus 5.5 · high", send_brief=lambda r, a: None,
                                 hc=lambda *a, **k: subprocess.CompletedProcess(a, 0, json.dumps({"address": "t50"}), "")), \
                mock.patch.object(agents.time, "sleep"), contextlib.redirect_stdout(out):
            msg = agents.ensure_role("implementor", dry=False, brief=False)
        self.assertIn("started at t50", msg)
        self.assertEqual(json.loads((pilot / "harness/roles.json").read_text())["implementor"]["handle"], "t50")
        self.assertIn("now name t50 instead of t3x", out.getvalue())
        self.assertIn("git -C", out.getvalue())
        self.assertEqual(json.loads(self.open_old.read_text())["terminal"]["handle"], "t50")

    def test_dry_run_changes_nothing(self):
        launch = self.tmp / "launch"
        launch.mkdir()
        (launch / "ri").write_text(f"cd {self.tmp}\n")
        with mock.patch.multiple(agents, LAUNCH=launch, role_terminal=lambda r: None):
            self.assertIn("would respawn", agents.ensure_role("implementor", dry=True, brief=False))
        self.assertEqual(json.loads(self.open_old.read_text())["terminal"]["handle"], "t3x")


ROLES = {"_note": "x", "transport": "herdr",
         "orchestrator": {"handle": "t1c", "where": "smi / Orchestrator", "agent": "claude"},
         "implementor": {"handle": "t3x", "where": "smi / Implementor", "agent": "claude"}}
WORKTREES_OK = "worktree /repo\nHEAD abc\nbranch refs/heads/main\n\nworktree /w2\nHEAD def\ndetached\n"
WORKTREES_PRUNABLE = WORKTREES_OK + "\nworktree /private/tmp/gone\nHEAD 123\ndetached\nprunable gitdir file points to non-existent location\n"


class PostReboot(unittest.TestCase):
    def fake_run(self, docker_ok=True, health="healthy", worktrees=WORKTREES_OK):
        calls = []

        def run(*cmd, timeout=60):
            calls.append(cmd)
            if cmd[:2] == ("docker", "info"):
                return subprocess.CompletedProcess(cmd, 0 if docker_ok else 1, "29.1.0" if docker_ok else "", "")
            if cmd[:2] == ("docker", "inspect"):
                return subprocess.CompletedProcess(cmd, 0, health, "")
            if cmd[0] == "git":
                return subprocess.CompletedProcess(cmd, 0, worktrees, "")
            raise AssertionError(cmd)
        return run, calls

    def checks(self, run, terminals=None, status=None):
        terminals = terminals if terminals is not None else [
            {"address": "t1c", "where": "smi / Orchestrator", "state": "live"},
            {"address": "t3x", "where": "smi / Implementor", "state": "live"}]
        status = status or (lambda key: {"ready": True, "generation": "1a05a042635841a6"})
        return agents.postreboot_checks(run=run, terminals=lambda: terminals, roles=lambda: ROLES, managed_status=status)

    def test_all_healthy(self):
        run, calls = self.fake_run()
        res = self.checks(run)
        self.assertTrue(all(ok for ok, _, _ in res), res)
        self.assertEqual([n for _, n, _ in res], ["docker", "postgres", "worktrees", "terminal:orchestrator", "terminal:implementor",
                                                   "managed:implementor", "managed:review_lead", "managed:validator"])
        self.assertTrue(all(c[:2] in {("docker", "info"), ("docker", "inspect")} or "list" in c for c in calls))

    def test_each_failure_is_reported(self):
        run, _ = self.fake_run(docker_ok=False, health="", worktrees=WORKTREES_PRUNABLE)
        res = dict((n, (ok, d)) for ok, n, d in self.checks(
            run, terminals=[{"address": "t3x", "where": "smi / Implementor", "state": "exited"}],
            status=lambda key: {"ready": key != "validator", "error": "drift"} if key != "review_lead" else (_ for _ in ()).throw(OSError())))
        self.assertFalse(res["docker"][0])
        self.assertEqual(res["postgres"], (False, "social-marketing-intelligence-postgres-1 missing"))
        self.assertFalse(res["worktrees"][0])
        self.assertIn("/private/tmp/gone", res["worktrees"][1])
        self.assertFalse(res["terminal:orchestrator"][0])
        self.assertFalse(res["terminal:implementor"][0])
        self.assertTrue(res["managed:implementor"][0])
        self.assertFalse(res["managed:review_lead"][0])
        self.assertIn("OSError", res["managed:review_lead"][1])
        self.assertFalse(res["managed:validator"][0])

    def test_command_exit_code_and_lines(self):
        for results, code in (([(True, "docker", "ok")], 0), ([(True, "docker", "ok"), (False, "postgres", "x")], 1)):
            out = io.StringIO()
            with mock.patch.object(agents, "postreboot_checks", lambda: results), contextlib.redirect_stdout(out):
                self.assertEqual(agents.cmd_postreboot(None), code)
            self.assertEqual(len(out.getvalue().splitlines()), len(results) + 1)

    def test_help_keeps_every_old_subcommand(self):
        out = subprocess.run([sys.executable, str(TOOLS / "agents.py"), "--help"], capture_output=True, text=True).stdout
        for sub in ("status", "tabs", "titles", "ensure", "postreboot"):
            self.assertIn(sub, out)


if __name__ == "__main__":
    unittest.main()
