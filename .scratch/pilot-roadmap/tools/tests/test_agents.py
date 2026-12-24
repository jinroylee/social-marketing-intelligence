"""agents.py: route retargeting after a respawn and the read-only post-reboot checks. Fake files and fake commands only."""

import contextlib
import io
import json
import shutil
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


class SecondWriter(unittest.TestCase):
    """implementor2: its record is only in roles-writer2.json, and its Orca tab is not a leftover."""

    MAIN = {"_note": "x", "transport": "herdr", "implementor": {"handle": "t3x", "where": "smi / Implementor", "agent": "claude"}}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.pilot, self.launch = self.tmp / "pilot", self.tmp / "launch"
        (self.pilot / "harness").mkdir(parents=True)
        self.launch.mkdir()
        self.main, self.second = self.pilot / "harness/roles.json", self.pilot / "harness/roles-writer2.json"
        self.main.write_text(json.dumps(self.MAIN))
        for name in ("ri", "ri2"):
            (self.launch / name).write_text(f"cd {self.tmp}\nclaude\n")
        self.sent = []

    def patched(self, terminals=(), **extra):
        def hc(*args, **_):
            self.sent.append(args)
            return subprocess.CompletedProcess(args, 0, json.dumps({"address": "t9z"}), "")
        values = {"PILOT": self.pilot, "LAUNCH": self.launch, "TABMAP": self.launch / "orca-tabs.json", "TICKETS": self.tmp / "tickets",
                  "herdr_terminals": lambda: list(terminals), "orca_tabs": list, "make_tab": lambda r, a: True,
                  "wait_banner": lambda a, e: "Opus 5.5 · high", "hc": hc, **extra}
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.multiple(agents, **values))
        stack.enter_context(mock.patch.object(agents.time, "sleep"))
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.err = stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        return stack

    def test_the_role_has_the_expectations_of_the_first_implementor(self):
        first, second = agents.ROLES["implementor"], agents.ROLES["implementor2"]
        self.assertEqual({k: second[k] for k in ("brief", "expect", "kind", "poteto")}, {k: first[k] for k in ("brief", "expect", "kind", "poteto")})
        self.assertEqual((second["launcher"], second["title"]), ("ri2", "Implementor 2"))
        for key in ("launcher", "title", "label"):
            self.assertEqual(len({cfg[key] for cfg in agents.ROLES.values()}), 5)

    def test_ensure_creates_the_second_file_and_leaves_roles_json_and_the_first_writer_alone(self):
        shutil.copytree(TOOLS.parent / "harness/role-briefs", self.pilot / "harness/role-briefs")
        before = self.main.read_bytes()
        first = {"address": "t3x", "where": "smi / Implementor", "state": "live"}
        with self.patched([first]):
            message = agents.ensure_role("implementor2", dry=False, brief=True)
        self.assertIn("started at t9z", message)
        self.assertEqual(self.main.read_bytes(), before)
        self.assertEqual(json.loads(self.second.read_text()), {"implementor2": {"handle": "t9z", "where": "smi / Implementor 2", "agent": "claude"}})
        self.assertFalse([args for args in self.sent if args[0] in ("kill", "rm")])
        self.assertIn("add '.scratch/pilot-roadmap/harness/roles-writer2.json' &&", self.out.getvalue())
        self.assertNotIn("roles.json", self.out.getvalue())
        [run] = [args for args in self.sent if args[0] == "run"]
        self.assertEqual((run[4], run[6], run[-1]), ("smi-implementor2", "where=smi / Implementor 2", str(self.launch / "ri2")))
        [brief] = [args[2] for args in self.sent if args[0] == "send"]
        for phrase in ("you are `implementor2`", "/Users/makinarocks/smi-b", "integration/pilot-roadmap-b", "brief understood"):
            self.assertIn(phrase, brief)

    def test_a_respawn_changes_only_the_file_of_its_role(self):
        self.second.write_text(json.dumps({"implementor2": {"handle": "t8a", "where": "smi / Implementor 2", "agent": "claude"}}))
        second = self.second.read_bytes()
        with self.patched():
            agents.ensure_role("implementor", dry=False, brief=False)
        self.assertEqual(self.second.read_bytes(), second)
        self.assertEqual(json.loads(self.main.read_text()), {**self.MAIN, "implementor": {**self.MAIN["implementor"], "handle": "t9z"}})
        main = self.main.read_bytes()
        with self.patched():
            agents.ensure_role("implementor2", dry=False, brief=False)
        self.assertEqual(self.main.read_bytes(), main)
        self.assertEqual(json.loads(self.second.read_text())["implementor2"]["handle"], "t9z")

    def test_a_missing_launcher_or_a_damaged_record_starts_nothing(self):
        self.second.write_text('{"implementor": {}}')
        with self.patched():
            self.assertIn("must hold one entry implementor2", agents.ensure_role("implementor2", dry=False, brief=False))
            self.assertEqual(set(agents.roles_json()), set(self.MAIN))
        self.assertIn("must hold one entry", self.err.getvalue())
        self.second.unlink()
        (self.launch / "ri2").unlink()
        with self.patched():
            self.assertIn("ri2 points to a missing directory", agents.ensure_role("implementor2", dry=False, brief=False))
        self.assertEqual(self.sent, [])
        self.assertFalse(self.second.exists())

    def test_status_shows_both_writers_with_their_own_handles(self):
        self.second.write_text(json.dumps({"implementor2": {"handle": "t8a", "where": "smi / Implementor 2", "agent": "claude"}}))
        terminals = [{"address": "t3x", "where": "smi / Implementor", "state": "live"}, {"address": "t8a", "where": "smi / Implementor 2", "state": "live"}]
        with self.patched(terminals, screen=lambda a: "Opus 5.5 with high effort", foreground=lambda a: "claude", run=lambda *a, **k: subprocess.CompletedProcess(a, 0, "", "")):
            agents.cmd_status(None)
        rows = {line.split()[0]: line.split() for line in self.out.getvalue().splitlines()}
        self.assertEqual((rows["implementor"][1], rows["implementor"][-1]), ("t3x", "ok"))
        self.assertEqual((rows["implementor2"][1], rows["implementor2"][-1]), ("t8a", "ok"))

    def test_tabs_closes_only_leftovers(self):
        repo = str(agents.REPO)
        tabs = [{"handle": "a", "title": "Implementor 2", "worktreePath": repo}, {"handle": "b", "title": "agent wrote this title", "worktreePath": repo},
                {"handle": "c", "title": "own shell", "worktreePath": "/Users/makinarocks/smi-b"}, {"handle": "d", "title": "Implementor (opus)", "worktreePath": repo},
                {"handle": "e", "title": "Implementor 23", "worktreePath": repo}, {"handle": "f", "title": "zsh", "worktreePath": repo}]
        (self.launch / "orca-tabs.json").write_text(json.dumps({"implementor2": "b"}))
        closed = []
        with self.patched(orca_tabs=lambda: tabs, run=lambda *a, **k: closed.append(a[4])):
            agents.cmd_tabs(mock.Mock(apply=True))
        self.assertEqual(closed, ["e", "f"])

    def test_the_command_line_accepts_the_role(self):
        with self.patched(), mock.patch.object(sys, "argv", ["agents.py", "ensure", "--role", "implementor2", "--dry-run"]):
            agents.main()
        self.assertIn("implementor2: would respawn from ri2", self.out.getvalue())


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
