#!/usr/bin/env python3
"""Status, tab tidy-up and recovery of the pipeline agents (see ORCHESTRATION.md at the repository root).

Usage (from anywhere):
  python3 .scratch/pilot-roadmap/tools/agents.py status
  python3 .scratch/pilot-roadmap/tools/agents.py tabs [--apply]
  python3 .scratch/pilot-roadmap/tools/agents.py titles
  python3 .scratch/pilot-roadmap/tools/agents.py ensure [--role ROLE ...] [--dry-run] [--no-brief] [--force]
  python3 .scratch/pilot-roadmap/tools/agents.py postreboot

status  Read-only. One line per role: herdr terminal, what runs in it, banner model, Codex usage limit, Orca tab, roles.json handle.
tabs    Lists the Orca tabs of this project. With --apply closes every tab that is not the orchestrator or one of the
        role tabs (they are leftovers: dead shells and old scrollback). Never touches tabs of other worktrees.
ensure  For each missing or dead role (or those named by --role): start its launcher in a new herdr terminal, skip Codex's
        update and hooks prompts, check the banner model, type /poteto-mode for the Implementor, send the role brief, replace the Orca
        tab, and write the new handle into harness/roles.json. Healthy roles are left alone. A Codex role at its usage limit is
        started but gets no brief; the output says when the limit clears. After each respawn it rewrites the terminal of
        every open route file (tools/tickets/*.route.json with no result file yet) that names the old terminal, and
        prints the exact git command to commit harness/roles.json and those route files. It never runs git commit.
postreboot  Read-only. One line per check: Docker, the PostgreSQL container health, prunable git worktrees, each
        roles.json terminal alive with its label, and the managed generations of implementor, review and validator
        ready. Exit 1 when a check fails. It starts, stops and respawns nothing.
Roles: answerer, implementor, implementor2, review_lead, validator. `implementor2` is the second writer (not managed): its
terminal record is in harness/roles-writer2.json, which ensure creates; roles.json never gets it.
The orchestrator (this session) is never started or stopped by this tool.
"""
from __future__ import annotations

import argparse, json, re, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import second_writer  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
PILOT = REPO / ".scratch/pilot-roadmap"
HERDR = str(Path.home() / ".local/bin/herdr-core")
LAUNCH = Path.home() / "smilaunch"
ROLES = {  # order = tab order
    "answerer": dict(launcher="ra", title="Answerer (fable)", label="smi / Answerer", brief="answerer", expect=r"Fable 5\.2", kind="claude"),
    "implementor": dict(launcher="ri", title="Implementor (opus)", label="smi / Implementor", brief="implementor", expect=r"Opus 5\.5", kind="claude", poteto=True),
    second_writer.ROLE: dict(launcher="ri2", title="Implementor 2", label="smi / Implementor 2", brief="implementor", expect=r"Opus 5\.5", kind="claude", poteto=True),
    "review_lead": dict(launcher="rr", title="Reviewer (sol)", label="smi / Reviewer", brief="reviewer", expect=r"GPT-6\.1-Sol", kind="codex"),
    "validator": dict(launcher="rv", title="Validator (opus)", label="smi / Validator", brief="validator", expect=r"Opus 5\.5", kind="claude"),
}
ORCH_TITLE = "Implementation orchestrator"
TICKETS = PILOT / "tools/tickets"
POSTGRES = "social-marketing-intelligence-postgres-1"


def run(*cmd, timeout=60):
    return subprocess.run(list(cmd), capture_output=True, text=True, timeout=timeout)


def hc(*args, timeout=60):
    return run(HERDR, *args, timeout=timeout)


def herdr_terminals():
    out = hc("ls", "--all")
    try:
        return json.loads(out.stdout)["terminals"]
    except Exception:
        return []


def screen(addr):
    return hc("read", addr).stdout


def foreground(addr):
    try:
        return " ".join(json.loads(hc("get", addr).stdout).get("foreground", {}).get("argv", []))
    except Exception:
        return ""


def role_terminal(role):
    cand = [t for t in herdr_terminals() if t.get("where") == ROLES[role]["label"] and t.get("state") == "live"]
    return cand[-1]["address"] if cand else None


def banner(text):
    m = re.search(r"((?:GPT|Opus|Sonnet|Fable|Haiku)[\w.\- ]*?)(?: with (\w+) effort| (\w+) ·)", text)
    return m.group(0).strip() if m else None


def usage_limit(text):
    if "hit your usage limit" not in text:
        return None
    m = re.search(r"try again at ([^.]*?\d{4}[^.]*?[AP]M)", " ".join(text.split()))
    return m.group(1) if m else "unknown time"


def orca_tabs():
    out = run("orca", "terminal", "list", "--json")
    try:
        d = json.loads(out.stdout)
        return d.get("result", d).get("terminals", [])
    except Exception:
        return []


def attach_running(addr):
    return bool(re.search(rf"herdr-core attach {re.escape(addr)}\b", run("ps", "-axo", "command").stdout))


TABMAP = LAUNCH / "orca-tabs.json"  # role -> Orca terminal handle (titles drift: the agents rewrite them)


def tab_map():
    try:
        return json.loads(TABMAP.read_text())
    except Exception:
        return {}


def save_tab(role, handle):
    m = tab_map(); m[role] = handle
    TABMAP.write_text(json.dumps(m, indent=1) + "\n")


def role_tab(role, tabs=None):
    """The Orca tab of a role: by saved handle, else by exact title."""
    tabs = tabs if tabs is not None else orca_tabs()
    h = tab_map().get(role)
    for t in tabs:
        if h and t["handle"] == h:
            return t
    for t in tabs:
        if t.get("title") == ROLES[role]["title"]:
            return t
    return None


def roles_json():
    """The terminal records of all roles, from roles.json and roles-writer2.json. Never write this result to a file."""
    roles = json.loads((PILOT / "harness/roles.json").read_text())
    try:
        return {**roles, **second_writer.record(PILOT / "harness")}
    except ValueError as exc:  # a damaged record of the second writer must not hide the other roles
        print(f"{second_writer.ROLE}: {exc}", file=sys.stderr)
        return roles


def save_handle(role, addr):
    """Write the new handle into the one file that holds the record of `role`. Returns the old handle."""
    path = second_writer.roles_file(role, PILOT / "harness")
    if role == second_writer.ROLE:
        rj = second_writer.record(PILOT / "harness") or {role: {"handle": None, "where": ROLES[role]["label"], "agent": ROLES[role]["kind"]}}
    else:
        rj = json.loads(path.read_text())
    old = rj[role].get("handle"); rj[role]["handle"] = addr
    path.write_text(json.dumps(rj, indent=2) + "\n")
    return old


def launcher_tree(role):
    path = LAUNCH / ROLES[role]["launcher"]
    if not path.exists():
        return None
    t = path.read_text()
    m = re.search(r"cd (\S+)", t)
    return Path(m.group(1)) if m else None


def cmd_status(_):
    rj = roles_json()
    tabs = orca_tabs()
    print(f"{'role':12} {'handle':6} {'running':26} {'banner/limit':44} {'orca tab':9} roles.json")
    for role, cfg in ROLES.items():
        addr = role_terminal(role)
        if not addr:
            print(f"{role:12} {'-':6} {'MISSING':26} {'':44} {'-':9} {rj.get(role, {}).get('handle')}")
            continue
        text = screen(addr)
        lim = usage_limit(text)
        info = f"USAGE LIMIT until {lim}" if lim else (banner(text) or "no banner on screen")
        fg = foreground(addr).split()
        run_ = " ".join(fg[:3])[:26] or "?"
        has_tab = role_tab(role, tabs) is not None and attach_running(addr)
        match = "ok" if rj.get(role, {}).get("handle") == addr else f"DIFFERS ({rj.get(role, {}).get('handle')})"
        print(f"{role:12} {addr:6} {run_:26} {info[:44]:44} {'yes' if has_tab else 'NO':9} {match}")
    pg = run("docker", "ps", "--format", "{{.Names}} {{.Status}}", "--filter", "name=postgres")
    print("postgres:", (pg.stdout.strip() or pg.stderr.strip()[:80] or "not running"))


def is_leftover(tab):
    title = tab.get("title") or ""
    wt = tab.get("worktreePath") or ""
    if title.startswith(ORCH_TITLE) or title in {c["title"] for c in ROLES.values()} or tab["handle"] in tab_map().values():
        return False
    return wt == str(REPO) or wt.startswith(str(Path.home() / "smi-h2"))


def cmd_tabs(a):
    tabs = orca_tabs()
    left = [t for t in tabs if is_leftover(t)]
    for t in tabs:
        print(("CLOSE " if t in left else "keep  "), t["handle"][:13], "|", t.get("title"), "|", (t.get("worktreePath") or "")[-40:])
    if not a.apply:
        print(f"{len(left)} leftover tab(s); rerun with --apply to close them.")
        return
    for t in left:
        run("orca", "terminal", "close", "--terminal", t["handle"], "--json")
    print(f"closed {len(left)} tab(s).")


def cmd_titles(_):
    """Re-apply the role titles (Claude Code and Codex rewrite their own tab titles while they work)."""
    tabs = orca_tabs()
    for role, cfg in ROLES.items():
        tab = role_tab(role, tabs)
        if not tab:
            print(f"{role}: no tab"); continue
        if tab.get("title") != cfg["title"]:
            run("orca", "terminal", "rename", "--terminal", tab["handle"], "--title", cfg["title"], "--json")
            print(f"{role}: renamed '{tab.get('title')}' -> '{cfg['title']}'")
        else:
            print(f"{role}: ok")


def handle_prompts(addr):
    for _ in range(6):
        text = screen(addr)
        if "Update available" in text and "Skip" in text:
            hc("keys", addr, "esc"); time.sleep(4)
        elif "Hooks need review" in text:
            hc("keys", addr, "3"); time.sleep(2); hc("keys", addr, "enter"); time.sleep(6)
        else:
            return


def wait_banner(addr, expect, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        handle_prompts(addr)
        text = screen(addr)
        if usage_limit(text) or re.search(expect, text):
            return text
        time.sleep(4)
    return screen(addr)


def make_tab(role, addr):
    cfg = ROLES[role]
    old_tab = role_tab(role)
    if old_tab:
        run("orca", "terminal", "close", "--terminal", old_tab["handle"], "--json")
    out = run("orca", "terminal", "create", "--worktree", f"path:{REPO}", "--title", cfg["title"], "--command", f"{HERDR} attach {addr}", "--json")
    handle = json.loads(out.stdout)["result"]["terminal"]["handle"]
    save_tab(role, handle)
    time.sleep(14)  # the login shell needs time before it accepts the typed command
    run("orca", "terminal", "send", "--terminal", handle, "--text", "", "--enter", "--json")
    for _ in range(20):
        if attach_running(addr):
            run("orca", "terminal", "rename", "--terminal", handle, "--title", cfg["title"], "--json")
            return True
        time.sleep(4)
    return False


def send_brief(role, addr):
    base = PILOT / "harness/role-briefs"
    extra = ("Reply with at most 3 lines and do nothing else: your role name, your exact model id as stated in your system prompt, and the words "
             "'brief understood'. Do not run tools and do not change files.")
    if role == "review_lead":
        extra = ("Reply with at most 4 lines and do nothing else: your role name, your exact model id, 'brief understood', and whether you CAN start "
                 "independent fresh subagents in this environment (yes or no, and the exact mechanism). Do not start any subagent now, do not run tools "
                 "and do not change files.")
    if role == second_writer.ROLE:
        extra = (f"CORRECTION for you: you are `{role}`, the second writer. Your worktree is {second_writer.TREE} on {second_writer.BRANCH}. It is not a "
                 "managed worktree. Your tickets name your database wrapper and your result file; they have no generation line.\n\n" + extra)
    hc("send", addr, (base / "COMMON.md").read_text() + "\n" + (base / f"{ROLES[role]['brief']}.md").read_text() + "\n\n" + extra)


def ensure_role(role, dry, brief, force=False):
    cfg = ROLES[role]
    tree = launcher_tree(role)
    if tree is None or not tree.exists():
        return f"{role}: launcher {cfg['launcher']} points to a missing directory ({tree}); fix the generation in the launcher first"
    if role == second_writer.ROLE:
        try:
            second_writer.record(PILOT / "harness")
        except ValueError as exc:
            return f"{role}: {exc}; correct or remove the file first"
    addr = role_terminal(role)
    if addr and not force:
        fg = foreground(addr)
        if ("claude" in fg or "codex" in fg) and re.search(cfg["expect"], screen(addr)):
            has_tab = role_tab(role) is not None and attach_running(addr)
            if has_tab:
                return f"{role}: healthy at {addr} (left alone)"
            if dry:
                return f"{role}: healthy at {addr}, would create its Orca tab"
            return f"{role}: healthy at {addr}; Orca tab " + ("created" if make_tab(role, addr) else "NOT attached")
    if dry:
        return f"{role}: would respawn from {cfg['launcher']} in {tree}"
    for t in herdr_terminals():
        if t.get("where") == cfg["label"]:
            hc("kill", t["address"]) if t.get("state") == "live" else hc("rm", t["address"])
    time.sleep(4)
    out = hc("run", "--bg", "--json", "--name", f"smi-{role.replace('_', '-')}", "--label", f"where={cfg['label']}", "--cwd", str(tree),
             "--no-parent", "--outlive-parent", "--keep", "--no-notify", str(LAUNCH / cfg["launcher"]))
    try:
        addr = json.loads(out.stdout)["address"]
    except Exception:
        return f"{role}: could not start ({out.stderr.strip()[:100]})"
    text = wait_banner(addr, cfg["expect"])
    lim = usage_limit(text)
    msg = f"{role}: started at {addr}, {banner(text) or 'no banner yet'}"
    old = save_handle(role, addr)
    for line in respawn_followup(role, old, addr):
        print(line)
    msg += "; tab " + ("ok" if make_tab(role, addr) else "NOT attached")
    if lim:
        return msg + f"; USAGE LIMIT until {lim}: no brief sent"
    if cfg.get("poteto"):
        for c in "/poteto-mode":
            hc("keys", addr, c)
        hc("keys", addr, "enter"); time.sleep(10)
        msg += "; /poteto-mode typed"
    if brief:
        send_brief(role, addr); msg += "; brief sent"
    return msg


def retarget_routes(old, new, tickets=None):
    """Point every open route file (no result file yet) that names terminal `old` at `new`. Returns the changed paths.
    Closed routes keep their old terminal as a record of where the ticket ran."""
    changed = []
    for path in sorted(Path(tickets or TICKETS).glob("*.route.json")):
        try:
            route = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        term = route.get("terminal")
        if not old or not isinstance(term, dict) or term.get("handle") != old or Path(route.get("result", "")).exists():
            continue
        term["handle"] = new
        path.write_text(json.dumps(route, indent=1) + "\n")
        changed.append(path)
    return changed


def respawn_followup(role, old, new, tickets=None):
    """Lines to print after a respawn: the rewritten routes and the git command the operator runs."""
    routes = retarget_routes(old, new, tickets)
    rel = [str(p.relative_to(REPO)) if p.is_relative_to(REPO) else str(p) for p in routes]
    name = second_writer.roles_file(role).name
    files = " ".join([f"'.scratch/pilot-roadmap/harness/{name}'", *(f"'{r}'" for r in rel)])
    return [f"{role}: {len(routes)} open route file(s) now name {new} instead of {old}" + (": " + ", ".join(rel) if rel else ""),
            f"{role}: commit now (the preflight holds on an uncommitted {name}): git -C '{REPO}' add {files} && "
            f"git -C '{REPO}' commit -m 'chore(scratch): {name} {role} handle {new} after respawn'"]


def postreboot_checks(run=run, terminals=herdr_terminals, roles=roles_json, managed_status=None, repo=REPO):
    """Read-only health checks after a reboot: [(ok, name, detail)]."""
    if managed_status is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from route import status as managed_status
    out = []
    info = run("docker", "info", "--format", "{{.ServerVersion}}")
    out.append((info.returncode == 0, "docker", f"server {info.stdout.strip()}" if info.returncode == 0 else "docker daemon not reachable"))
    health = run("docker", "inspect", "-f", "{{.State.Health.Status}}", POSTGRES).stdout.strip()
    out.append((health == "healthy", "postgres", f"{POSTGRES} {health or 'missing'}"))
    wt = run("git", "-C", str(repo), "worktree", "list", "--porcelain")
    prunable = [b.split("\n", 1)[0].removeprefix("worktree ") for b in wt.stdout.split("\n\n") if "\nprunable" in b]
    out.append((wt.returncode == 0 and not prunable, "worktrees",
                "no prunable worktree" if wt.returncode == 0 and not prunable else f"prunable: {prunable[:3]} (run git worktree prune)" if prunable else "git worktree list failed"))
    live = {t.get("address"): t for t in terminals()}
    for role, v in roles().items():
        if isinstance(v, dict) and "handle" in v:
            t = live.get(v["handle"]) or {}
            ok = t.get("state") == "live" and t.get("where") == v.get("where")
            out.append((ok, f"terminal:{role}", f"{v['handle']} {v.get('where')}" + ("" if ok else f" not alive or label differs (state={t.get('state')}, where={t.get('where')})")))
    for key in ("implementor", "review_lead", "validator"):
        try:
            st = managed_status(key)
        except Exception as exc:  # a failed status read is a failed check, never a crash
            st = {"error": type(exc).__name__}
        ok = bool(st.get("ready"))
        out.append((ok, f"managed:{key}", f"ready gen={str(st.get('generation'))[:8]}" if ok else f"not ready {str(st.get('error') or st.get('reason') or '')[:60]}"))
    return out


def cmd_postreboot(_):
    results = postreboot_checks()
    for ok, name, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name:24} {detail}")
    bad = sum(not ok for ok, _, _ in results)
    print(f"POSTREBOOT {'PASS' if not bad else f'FAIL ({bad})'}")
    return 1 if bad else 0


def cmd_ensure(a):
    for role in (a.role or list(ROLES)):
        print(ensure_role(role, a.dry_run, not a.no_brief, a.force))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("status").set_defaults(fn=cmd_status)
    t = s.add_parser("tabs"); t.add_argument("--apply", action="store_true"); t.set_defaults(fn=cmd_tabs)
    s.add_parser("titles").set_defaults(fn=cmd_titles)
    s.add_parser("postreboot").set_defaults(fn=cmd_postreboot)
    e = s.add_parser("ensure"); e.add_argument("--role", action="append", choices=list(ROLES)); e.add_argument("--dry-run", action="store_true")
    e.add_argument("--no-brief", action="store_true"); e.add_argument("--force", action="store_true", help="respawn even healthy roles"); e.set_defaults(fn=cmd_ensure)
    a = p.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
