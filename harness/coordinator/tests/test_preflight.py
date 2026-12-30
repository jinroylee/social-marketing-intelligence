"""preflight.py: /status parsing, the session-file quota fallback and the correction-dispatch check.
Recorded screens and fake files only; main() runs with a fake subprocess layer."""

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
import preflight  # noqa: E402

FULL_CARD = """>_ OpenAI Codex (v0.130.0)
 Model:            gpt-6.1-sol (reasoning high)
 Directory:        ~/smi-h2/sources/review/x/tree
 Permissions:      Full Access
 5h limit:         [██████████░░░░] 71% left (resets 16:10)
 Weekly limit:     [████░░░░░░░░░░] 34% left (resets 09:00 on 7 Dec)
"""
# A 33-line pane: the header and the model lines scrolled off; only the end of the newest card stays.
SCROLLED = "\n".join(["› previous turn"] * 26) + """
 Directory:        ~/smi-h2/sources/review/x/tree
 Permissions:      Full Access
 5h limit:         [██████████░░░░] 64% left (resets 16:10)
 Weekly limit:     [████░░░░░░░░░░] 30% left (resets 09:00 on 7 Dec)
› """
OLD_THEN_NEW = FULL_CARD + "\n› /status\n Permissions:      Read Only\n 5h limit:   [█] 12% left\n Weekly limit: [█] 9% left\n"


class ParseStatus(unittest.TestCase):
    def test_full_card_with_header(self):
        self.assertEqual(preflight.parse_status(FULL_CARD), {"5h": 71, "weekly": 34, "permissions": "Full Access"})

    def test_header_scrolled_off_still_reads_the_card(self):
        self.assertEqual(preflight.parse_status(SCROLLED), {"5h": 64, "weekly": 30, "permissions": "Full Access"})

    def test_newest_card_wins(self):
        self.assertEqual(preflight.parse_status(OLD_THEN_NEW), {"5h": 12, "weekly": 9, "permissions": "Read Only"})

    def test_screen_without_a_card_gives_none(self):
        self.assertEqual(preflight.parse_status("› hello\n"), {"5h": None, "weekly": None, "permissions": None})


class SessionQuota(unittest.TestCase):
    def write(self, root, name, records, mtime):
        path = root / "2026/12/02" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r) + "\n" for r in records))
        import os
        os.utime(path, (mtime, mtime))
        return path

    def limits(self, used5, usedw):
        return {"type": "event_msg", "payload": {"type": "token_count", "rate_limits": {
            "limit_id": "secret-looking-id", "primary": {"used_percent": used5, "window_minutes": 300, "resets_at": 1},
            "secondary": {"used_percent": usedw, "window_minutes": 10080, "resets_at": 2},
            "credits": {"balance": "do-not-print"}}}}

    def test_newest_file_last_record(self):
        root = Path(tempfile.mkdtemp())
        self.write(root, "old.jsonl", [self.limits(90.0, 90.0)], 1000)
        self.write(root, "new.jsonl", [{"payload": {"type": "message", "text": "rate_limits mentioned"}},
                                       self.limits(10.0, 50.0), self.limits(25.5, 60.0), "not json"], 2000)
        self.assertEqual(preflight.session_quota(root), {"5h": 74, "weekly": 40})

    def test_no_sessions_gives_none_and_prints_nothing(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(preflight.session_quota(Path(tempfile.mkdtemp()) / "missing"), {"5h": None, "weekly": None})
        self.assertEqual(out.getvalue(), "")

    def test_codex_status_uses_the_fallback_only_without_limit_lines(self):
        root = Path(tempfile.mkdtemp())
        self.write(root, "s.jsonl", [self.limits(20.0, 30.0)], 2000)
        real = preflight.session_quota
        with mock.patch.object(preflight, "run"), mock.patch.object(preflight.time, "sleep"), \
                mock.patch.object(preflight, "session_quota", lambda: real(root)):
            with mock.patch.object(preflight, "screen", return_value=[" Permissions:      Full Access", "› "]):
                st = preflight.codex_status("t1")
            self.assertEqual((st["5h"], st["weekly"], st["permissions"]), (80, 70, "Full Access"))
            self.assertIn("sessions", st["quota_source"])
            with mock.patch.object(preflight, "screen", return_value=SCROLLED.splitlines()):
                st = preflight.codex_status("t1")
            self.assertEqual((st["5h"], st["weekly"], st["quota_source"]), (64, 30, "screen"))


DECISIONS = """## X1-R1-C2
DECISION: a
RULE: Keep the cap at 100 records and say so in the docs.
WHY: The cap is installed.

## X1-R1-Q1
DECISION: b
RULE: The label reads "partial" when any member is missing.
WHY: Clear wording.
"""
ACCEPTED_OK = """# X1 round 1
Decisions: answers/X1-r1-ans-decisions.md.

## C1 — REAL, MAJOR
**CORRECTION INSTRUCTION**
- Behaviour: fix the loop. This finding has no Answerer decision, so no mark is needed.

## C2 — PRODUCT DECISION
> RULE: Keep the cap at
> 100 records and say so in the docs.
**CORRECTION INSTRUCTION (C2)**
- Behaviour (superseded by the RULE): raise the cap to 500.
- Test first (consistent with the RULE): a 101-record read shows the cap note.

Q1 RULE: The label reads "partial" when any member is missing.
"""


class AcceptedRules(unittest.TestCase):
    def pilot(self, accepted, decisions=DECISIONS, extra=None):
        root = Path(tempfile.mkdtemp())
        (root / "reviews/X1-r1").mkdir(parents=True)
        (root / "answers").mkdir()
        (root / "reviews/X1-r1/accepted.md").write_text(accepted)
        (root / "answers/X1-r1-ans-decisions.md").write_text(decisions)
        for name, text in (extra or {}).items():
            (root / "answers" / name).write_text(text)
        return root

    TICKET = "Fix the findings of /abs/harness/state/reviews/X1-r1/accepted.md (control checkout copy)."

    def test_quoted_rules_and_marked_lines_pass(self):
        self.assertEqual(preflight.accepted_rules_problems(self.TICKET, self.pilot(ACCEPTED_OK)), [])

    def test_paraphrased_rule_holds(self):
        text = ACCEPTED_OK.replace("100 records and say so", "100 records and document it")
        problems = preflight.accepted_rules_problems(self.TICKET, self.pilot(text))
        self.assertEqual(problems, ["X1-R1-C2: the RULE line of answers/X1-r1-ans-decisions.md is not quoted word for word"])

    def test_question_rule_must_also_be_quoted(self):
        text = ACCEPTED_OK.replace('Q1 RULE: The label reads "partial" when any member is missing.\n', "")
        problems = preflight.accepted_rules_problems(self.TICKET, self.pilot(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("X1-R1-Q1", problems[0])

    def test_unmarked_validator_line_of_a_decided_finding_holds(self):
        text = ACCEPTED_OK.replace("- Behaviour (superseded by the RULE): raise", "- Behaviour: raise")
        problems = preflight.accepted_rules_problems(self.TICKET, self.pilot(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("X1-r1-C2: Validator instruction line not marked", problems[0])

    def test_section_heading_gives_the_candidate_of_an_unnamed_instruction(self):
        text = ACCEPTED_OK.replace("**CORRECTION INSTRUCTION (C2)**", "**CORRECTION INSTRUCTION**").replace(
            "- Test first (consistent with the RULE)", "- Test first")
        problems = preflight.accepted_rules_problems(self.TICKET, self.pilot(text))
        self.assertEqual(len(problems), 1)
        self.assertIn("Test first", problems[0])

    def test_ticket_without_accepted_path_holds(self):
        self.assertEqual(preflight.accepted_rules_problems("Fix the bugs.", self.pilot(ACCEPTED_OK)),
                         ["the correction ticket names no reviews/<round>/accepted.md"])

    def test_missing_accepted_file_and_missing_cited_decisions_hold(self):
        root = self.pilot(ACCEPTED_OK.replace("answers/X1-r1-ans-decisions.md", "answers/X1-r1-gone-decisions.md"))
        problems = preflight.accepted_rules_problems(self.TICKET + " reviews/X9-r1/accepted.md", root)
        self.assertIn("X9-r1: accepted.md missing", problems)
        self.assertIn("X1-r1: cited decisions file answers/X1-r1-gone-decisions.md missing", problems)

    def test_suffixed_same_round_file_counts_and_other_rounds_do_not(self):
        extra = {"X1-r1c-ans-decisions.md": "## X1-R1-C3\nDECISION: a\nRULE: Use the shared reader.\nWHY: one rule.\n",
                 "X1-r10-ans-decisions.md": "## X1-R10-C1\nDECISION: a\nRULE: Not this round.\nWHY: other.\n"}
        problems = preflight.accepted_rules_problems(self.TICKET, self.pilot(ACCEPTED_OK, extra=extra))
        self.assertEqual(problems, ["X1-R1-C3: the RULE line of answers/X1-r1c-ans-decisions.md is not quoted word for word"])


class MainCorrectionPhase(unittest.TestCase):
    """main() with a fake subprocess layer: the target is the Claude Answerer, so no /status is typed."""

    def fake_run(self, *cmd, timeout=30):
        out = ""
        if cmd[0] == "docker":
            out = "healthy"
        elif cmd[0] == "claude":
            out = json.dumps({"loggedIn": True, "loginExpiresAt": "2099-01-01T00:00:00Z"})
        elif cmd[0] == preflight.HC and cmd[1] == "ls":
            out = json.dumps({"terminals": [{"address": v["handle"], "where": v["where"], "status": "idle"}
                                            for v in preflight.ROLES.values() if isinstance(v, dict) and "handle" in v]})
        elif cmd[0] == preflight.HC and cmd[1] == "read":
            out = json.dumps({"text": "❯ "})
        elif cmd[0].endswith("python"):
            out = str(preflight.REPO / "src") + "/smi_ingestion/__init__.py"
        return subprocess.CompletedProcess(cmd, 0, out, "")

    def run_main(self, *argv):
        out = io.StringIO()
        state = AcceptedRules().pilot(ACCEPTED_OK)
        bad = state / "reviews/X2-r1/accepted.md"
        bad.parent.mkdir()
        bad.write_text(ACCEPTED_OK.replace("X1", "X2").replace("100 records and say so", "100 records and document it"))
        (state / "answers/X2-r1-ans-decisions.md").write_text(DECISIONS.replace("X1", "X2"))
        with mock.patch.object(preflight, "run", self.fake_run), mock.patch.object(preflight.settings, "STATE", state), \
                mock.patch.object(sys, "argv", ["preflight.py", *argv]), \
                contextlib.redirect_stdout(out):
            preflight.results.clear()
            code = preflight.main()
        return code, out.getvalue()

    def ticket(self, text):
        f = Path(tempfile.mkdtemp()) / "T-fix.txt"
        f.write_text(text)
        return str(f)

    def test_correction_without_ticket_holds(self):
        code, out = self.run_main("--role", "answerer", "--phase", "correction")
        self.assertEqual(code, 1)
        self.assertIn("FAIL  accepted-rules", out)
        self.assertIn("needs --ticket", out)

    def test_correction_with_paraphrased_round_holds_with_the_reason(self):
        code, out = self.run_main("--role", "answerer", "--phase", "correction", "--ticket", self.ticket("reviews/X2-r1/accepted.md"))
        self.assertEqual(code, 1)
        self.assertIn("X2-R1-C2: the RULE line", out)
        self.assertIn("PREFLIGHT HOLD", out)

    def test_correction_with_compliant_round_passes_the_check(self):
        code, out = self.run_main("--role", "answerer", "--phase", "correction", "--ticket", self.ticket("reviews/X1-r1/accepted.md"))
        self.assertIn("PASS  accepted-rules", out)

    def test_other_phases_do_not_run_the_check(self):
        code, out = self.run_main("--role", "answerer", "--phase", "answer", "--ticket", self.ticket("reviews/X2-r1/accepted.md"))
        self.assertNotIn("accepted-rules", out)

    def test_help_lists_every_old_option_and_ticket(self):
        out = subprocess.run([sys.executable, str(TOOLS / "preflight.py"), "--help"], capture_output=True, text=True).stdout
        for opt in ("--role", "--phase", "--cost5h", "--costweek", "--login-hours", "--no-status", "--ticket"):
            self.assertIn(opt, out)


class SecondWriter(unittest.TestCase):
    """main() for implementor2: every generic check, its own worktree, and no managed-source check."""

    ENTRY = {"implementor2": {"handle": "t9z", "where": "smi / Implementor 2", "agent": "claude"}}

    def run_main(self, role="implementor2", entry=ENTRY, branch=preflight.second_writer.BRANCH, dirty="", missing=False, changes=None):
        self.commands = []
        base = MainCorrectionPhase()

        def fake_run(*cmd, timeout=30):
            self.commands.append(cmd)
            for prefix, answer in (changes or {}).items():
                if cmd[:len(prefix)] == prefix:
                    return subprocess.CompletedProcess(cmd, 0, answer, "")
            if cmd[:3] == ("git", "-C", preflight.second_writer.TREE):
                if missing:
                    return subprocess.CompletedProcess(cmd, 128, "", "fatal")
                return subprocess.CompletedProcess(cmd, 0, branch + "\n" if cmd[3] == "rev-parse" else dirty, "")
            return base.fake_run(*cmd, timeout=timeout)

        def record():
            if isinstance(entry, Exception):
                raise entry
            return entry
        import route
        out = io.StringIO()
        with mock.patch.object(preflight, "run", fake_run), mock.patch.object(preflight.second_writer, "record", record), \
                mock.patch.dict(preflight.ROLES), mock.patch.object(preflight, "CODEX_ROLES", []), \
                mock.patch.object(route, "status", side_effect=lambda key: {"ready": False}) as managed, \
                mock.patch.object(route, "LAYOUT", self.layout()), \
                mock.patch.object(sys, "argv", ["preflight.py", "--role", role, "--phase", "plan"]), contextlib.redirect_stdout(out):
            preflight.ROLES.pop("implementor2", None)
            preflight.results.clear()
            code = preflight.main()
        self.managed = managed.call_count
        lines = [line.split(None, 2) for line in out.getvalue().splitlines()[:-1]]
        return code, {line[1]: line[0] for line in lines}, out.getvalue()

    def layout(self):
        root = Path(tempfile.mkdtemp())
        (root / "layout.json").write_text("{}")
        return root

    def test_a_ready_second_writer_passes_with_each_generic_check(self):
        code, checks, out = self.run_main()
        self.assertEqual(set(checks.values()), {"PASS"}, out)
        self.assertEqual(code, 0)
        for name in ("postgres", "claude-login", "handle:implementor2", "handle:implementor", "idle:implementor2", "worktree:implementor2", "clean-worktree"):
            self.assertIn(name, checks)
        self.assertEqual(self.managed, 0)
        self.assertFalse([name for name in checks if name.startswith("managed-source")])
        self.assertIn(("git", "-C", preflight.second_writer.TREE, "status", "--porcelain", "--untracked-files=no"), self.commands)

    def test_a_missing_worktree_a_wrong_branch_and_a_dirty_tree_hold(self):
        for case, text in (({"missing": True}, "not a git worktree"), ({"branch": "integration/pilot-roadmap"}, f"must be {preflight.second_writer.BRANCH}"),
                           ({"branch": "HEAD"}, f"must be {preflight.second_writer.BRANCH}"), ({"dirty": " M src/a.py\n"}, "tracked changes: 1")):
            code, checks, out = self.run_main(**case)
            self.assertEqual((code, {name for name, state in checks.items() if state == "FAIL"}), (1, {"worktree:implementor2"}), case)
            self.assertIn(text, out)

    def test_a_missing_or_damaged_record_holds(self):
        for entry, failed in (({}, {"record:implementor2"}), (ValueError("damaged"), {"record:implementor2", "roles-writer2"})):
            code, checks, _ = self.run_main(entry=entry)
            self.assertEqual((code, {name for name, state in checks.items() if state == "FAIL"}), (1, failed))

    def test_each_generic_check_still_holds(self):
        gone = json.dumps({"terminals": [{"address": v["handle"], "where": v["where"], "status": "idle"} for v in preflight.ROLES.values()
                                         if isinstance(v, dict) and "handle" in v and v["where"] != "smi / Implementor 2"]})
        python = str(preflight.REPO / ".venv/bin/python")
        for prefix, answer, failed in ((("docker",), "starting", "postgres"), (("claude",), "{}", "claude-login"), ((preflight.HC, "ls"), gone, "handle:implementor2"),
                                       ((preflight.HC, "read", "t9z"), json.dumps({"text": "Working (3s)"}), "idle:implementor2"),
                                       ((python,), "/other/src/smi_ingestion/__init__.py", "control-venv"),
                                       (("git", "status", "--porcelain", "--untracked-files=no"), " M x", "clean-worktree")):
            code, checks, out = self.run_main(changes={prefix: answer})
            self.assertEqual((code, checks.get(failed)), (1, "FAIL"), out)

    def test_the_other_roles_keep_the_managed_check_and_do_not_read_the_second_writer(self):
        code, checks, _ = self.run_main(role="implementor", entry=ValueError("damaged"), missing=True)
        self.assertEqual((code, {name for name, state in checks.items() if state == "FAIL"}, self.managed), (1, {"managed-source:implementor"}, 1))
        self.assertFalse([name for name in checks if "implementor2" in name or "writer2" in name])


if __name__ == "__main__":
    unittest.main()
