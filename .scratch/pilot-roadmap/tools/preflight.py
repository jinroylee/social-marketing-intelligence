#!/usr/bin/env python3
"""Preflight before every dispatch (harness v2, section 9). Any failed check means HOLD: do not dispatch.

Usage: python3 .scratch/pilot-roadmap/tools/preflight.py --role ROLE --phase PHASE [--cost5h N] [--costweek N]
                                                       [--no-status] [--login-hours H]
  ROLE  : implementor | answerer | validator | review_lead | claude-only
  PHASE : plan | answer | implement | correction | stepback | vote | review | gate | holdout | retro
Checks:
  1. PostgreSQL container healthy.
  2. Claude login: logged in and expiry more than --login-hours (default 8) away; no login error on the
     review-lead screen. Only loggedIn/loginExpiresAt are read; nothing else from auth status is printed.
  3. Codex 5-hour and weekly quota left >= the estimated phase cost (types /status into an IDLE Codex tab).
  4. Full Access on every idle Codex tab (a busy tab is reported and must not be the dispatch target).
  5. Terminal handles in harness/roles.json exist in herdr with the recorded "where" label; the target is idle
     (herdr status idle, no busy marker, no "open in another app" lock).
  6. Clean worktree: no tracked changes; no untracked files outside the allowed scratch paths.
Exit 0 = PASS, 1 = HOLD. Prints one line per check.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ROLES = json.loads((HERE.parent / "harness" / "roles.json").read_text())
CODEX_ROLES = [r for r, v in ROLES.items() if isinstance(v, dict) and v.get("agent") == "codex"]
# Estimated Codex cost per phase in percentage points (5h window, weekly). Revise from metrics.md.
COST = {"plan": (15, 3), "answer": (10, 2), "implement": (60, 10), "correction": (40, 6), "stepback": (10, 2),
        "vote": (25, 4), "review": (0, 0), "gate": (0, 0), "holdout": (0, 0), "retro": (0, 0)}
HC = str(Path.home() / ".local/bin/herdr-core")  # herdr CLI (transport since 2026-11-17; was Orca)
ALLOWED_UNTRACKED = (".scratch/pilot-roadmap/implementor/", ".scratch/pilot-roadmap/harness/check-records/")
results: list[tuple[bool, str, str]] = []
HSTATUS: dict[str, str | None] = {}


def check(ok: bool, name: str, detail: str) -> bool:
    results.append((ok, name, detail))
    return ok


def run(*cmd: str, timeout: int = 30) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=REPO)


def screen(handle: str) -> list[str]:
    out = run(HC, "read", handle, "--json")
    return json.loads(out.stdout).get("text", "").splitlines()


def idle(role: str, lines: list[str]) -> bool:
    text = "\n".join(lines[-12:])
    if HSTATUS.get(ROLES[role]["handle"]) not in ("idle", "done") or re.search(r"open in another app|read-only or unavailable", text, re.I):
        return False
    if re.search(r"esc to interrupt|Working \(|Running…|thinking…", text, re.I):
        return False
    if ROLES[role]["agent"] == "codex":
        return "Ask Codex to do anything" in text or bool(re.search(r"^›[ \xa0]?$", text, re.M))
    # Empty prompt, or Claude Code's grey placeholder/suggestion text (herdr `send` itself refuses a person's draft).
    return bool(re.search(r"^❯([ \xa0].*)?$", text, re.M))


def codex_status(handle: str) -> dict:
    # herdr `send` wraps text in <hc> tags (it would reach Codex as a chat turn); type the slash command as keys.
    run(HC, "keys", handle, *"/status")
    time.sleep(1)
    run(HC, "keys", handle, "enter")
    time.sleep(4)
    text = "\n".join(screen(handle))
    block = text[text.rfind("OpenAI Codex"):]
    def pct(label: str) -> int | None:
        m = re.search(label + r":.*?(\d+)% left", block)
        return int(m.group(1)) if m else None
    perm = re.search(r"Permissions:\s+(.+)", block)
    return {"5h": pct("5h limit"), "weekly": pct("Weekly limit"), "permissions": perm.group(1).strip() if perm else None}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--role", required=True, choices=[*[r for r, v in ROLES.items() if isinstance(v, dict) and "handle" in v and r != "orchestrator"], "claude-only"])
    p.add_argument("--phase", required=True, choices=sorted(COST))
    p.add_argument("--cost5h", type=int)
    p.add_argument("--costweek", type=int)
    p.add_argument("--login-hours", type=float, default=8)
    p.add_argument("--no-status", action="store_true", help="skip typing /status (quota/permission unchecked = HOLD for Codex roles)")
    a = p.parse_args()
    cost5h, costweek = COST[a.phase]
    cost5h = a.cost5h if a.cost5h is not None else cost5h
    costweek = a.costweek if a.costweek is not None else costweek

    health = run("docker", "inspect", "-f", "{{.State.Health.Status}}", "social-marketing-intelligence-postgres-1")
    check(health.stdout.strip() == "healthy", "postgres", health.stdout.strip() or "container missing")

    auth = json.loads(run("claude", "auth", "status", "--json").stdout or "{}")
    expires = auth.get("loginExpiresAt")
    hours = (dt.datetime.fromisoformat(expires.replace("Z", "+00:00")) - dt.datetime.now(dt.timezone.utc)).total_seconds() / 3600 if expires else -1
    check(bool(auth.get("loggedIn")) and hours > a.login_hours, "claude-login", f"loggedIn={auth.get('loggedIn')} hours_left={hours:.1f}")

    terms = json.loads(run(HC, "ls", "--json").stdout or "{}").get("terminals", [])
    listed = {t.get("address"): t.get("where") for t in terms}
    HSTATUS.update({t.get("address"): t.get("status") for t in terms})
    screens = {}
    for role, v in ROLES.items():
        if not isinstance(v, dict) or "handle" not in v:
            continue
        ok = listed.get(v["handle"]) == v["where"]
        check(ok, f"handle:{role}", v["handle"] + " " + v["where"] + ("" if ok else " MISSING or label changed — remap roles.json"))
        if ok and role != "orchestrator":
            screens[role] = screen(v["handle"])
    review = "\n".join(screens.get("review_lead", []))
    check(not re.search(r"Login reached its time limit|Please run /login|OAuth token has expired", review), "review-lead-login-screen", "no login error on screen" if review else "screen unreadable")

    target = a.role if a.role in ROLES else None
    if target:
        check(target in screens and idle(target, screens[target]), f"idle:{target}", "target tab idle" if target in screens and idle(target, screens[target]) else "target tab busy or unreadable")

    # H2 managed routing (activated 2026-11-18): the target's terminal must sit in its ready managed source.
    sys.path.insert(0, str(HERE))
    from route import LAYOUT, MANAGED, status as h2_status
    if target in MANAGED and (LAYOUT / "layout.json").exists():
        st = h2_status(target)
        fg = json.loads(run(HC, "get", ROLES[target]["handle"], "--json").stdout or "{}").get("foreground", {})
        ok = bool(st.get("ready")) and fg.get("cwd") == st.get("paths", {}).get("source")
        check(ok, f"h2-source:{target}", f"ready={st.get('ready')} sha={str(st.get('sha'))[:7]} gen={str(st.get('generation'))[:8]}"
              + ("" if ok else f" terminal cwd {fg.get('cwd')} != managed source"))

    quota_seen = None
    for role in CODEX_ROLES:
        if role not in screens:
            continue
        joined = " ".join(screens[role])
        if "hit your usage limit" in joined:
            # A Codex tab at its usage limit looks busy or unreadable; say so plainly (and when it clears).
            m = re.search(r"try again at ([^.]*?\d{1,2}:\d{2}\s*[AP]M)", joined)
            when = f"clears {m.group(1)}" if m else "no reset time shown"
            # Fatal only when this dispatch needs Codex: the target is this role, or the phase has a Codex cost.
            needs = role == target or cost5h > 0 or costweek > 0
            check(not needs, f"codex-usage-limit:{role}", "usage limit hit; " + when + ("" if needs else " (not needed: target runs Claude Code and the phase costs no Codex)"))
            continue
        if not idle(role, screens[role]):
            check(role != target, f"full-access:{role}", "busy, not checked" + (" (dispatch target!)" if role == target else ""))
            continue
        if a.no_status:
            check(ROLES.get(a.role, {}).get("agent") != "codex", f"full-access:{role}", "skipped (--no-status)")
            continue
        st = codex_status(ROLES[role]["handle"])
        check(st["permissions"] == "Full Access", f"full-access:{role}", str(st["permissions"]))
        if st["5h"] is not None:
            quota_seen = st
    if quota_seen:
        check(quota_seen["5h"] >= cost5h and quota_seen["weekly"] >= costweek, "codex-quota",
              f"5h {quota_seen['5h']}% (need {cost5h}), weekly {quota_seen['weekly']}% (need {costweek})")
    elif ROLES.get(a.role, {}).get("agent") != "codex":
        check(True, "codex-quota", "n/a (target runs Claude Code)")
    else:
        check(cost5h == 0 and costweek == 0, "codex-quota", "not read" + ("" if cost5h == costweek == 0 else f" (need 5h {cost5h}, weekly {costweek})"))

    # H2 incident (2026-11-19): a worker re-synced the control .venv so its editable install pointed at a writer tree.
    # Hold when the control environment no longer imports the application from the control checkout's own src.
    venv_py = REPO / ".venv" / "bin" / "python"
    if venv_py.exists():
        probe = run(str(venv_py), "-I", "-c", "import smi_ingestion,sys;print(smi_ingestion.__file__)")
        want = str(REPO / "src") + "/"
        check(probe.returncode == 0 and probe.stdout.strip().startswith(want), "control-venv",
              "imports from the control src" if probe.returncode == 0 and probe.stdout.strip().startswith(want) else "control .venv does not import smi_ingestion from the control src (re-sync with `env -u VIRTUAL_ENV uv sync --locked --inexact`)")
    tracked = run("git", "status", "--porcelain", "--untracked-files=no").stdout.strip()
    untracked = [l[3:] for l in run("git", "status", "--porcelain").stdout.splitlines() if l.startswith("?? ")]
    stray = [u for u in untracked if not u.startswith(ALLOWED_UNTRACKED)]
    check(not tracked and not stray, "clean-worktree", "clean" if not tracked and not stray else f"tracked changes: {len(tracked.splitlines())}; stray untracked: {stray[:5]}")

    for ok, name, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name:28} {detail}")
    verdict = all(ok for ok, _, _ in results)
    print(f"PREFLIGHT {'PASS' if verdict else 'HOLD'} role={a.role} phase={a.phase} at {dt.datetime.now().astimezone().isoformat(timespec='seconds')}")
    return 0 if verdict else 1


if __name__ == "__main__":
    raise SystemExit(main())
