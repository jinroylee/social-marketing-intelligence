#!/usr/bin/env python3
"""Run the shared check once for the current commit and record the result (harness v2, step 10).

Usage: python3 .scratch/pilot-roadmap/tools/check_record.py [--repo PATH] [--label TEXT]

The script, not the agent, writes the record:
  .scratch/pilot-roadmap/harness/check-records/<sha>.json   (latest record for that SHA)
  .scratch/pilot-roadmap/harness/check-records/<sha>-<utc>.log
  .scratch/pilot-roadmap/harness/check-records/index.jsonl   (append-only)
Records are written under the main repository even when --repo is another worktree.

Refuses to run when tracked files have uncommitted changes, so the record always maps to a SHA.
Interim version: until H1 lands, tools/check.py still runs pytest with --maxfail=1; the record
says so in "maxfail_1". Prints only counts, never environment values.
Exit code: the shared check's exit code (2 when the tree is not clean).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

RECORDS = Path(__file__).resolve().parents[1] / "harness" / "check-records"
COMMAND = ["uv", "run", "--locked", "python", "tools/check.py"]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def counts(log: str) -> dict:
    py = {}
    summary = [line for line in log.splitlines() if re.search(r"\b(passed|failed|error|errors)\b.* in [\d.]+s", line)]
    if summary:
        for number, word in re.findall(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed|deselected)", summary[-1]):
            py[word.rstrip("s") if word.startswith("error") else word] = int(number)
    node = {k: int(v) for k, v in re.findall(r"^# (pass|fail|skipped|todo|cancelled) (\d+)$", log, re.M)}
    return {"python": py, "node": node}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--label", default="")
    args = parser.parse_args()
    repo = Path(git(args.repo, "rev-parse", "--show-toplevel"))
    if git(repo, "status", "--porcelain", "--untracked-files=no"):
        print("check_record: tracked files have uncommitted changes; commit first. No record written.", file=sys.stderr)
        return 2
    sha = git(repo, "rev-parse", "HEAD")
    RECORDS.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = RECORDS / f"{sha[:12]}-{stamp}.log"
    started = dt.datetime.now().astimezone()
    t0 = time.monotonic()
    with log_path.open("w") as log_file:
        proc = subprocess.Popen(COMMAND, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            sys.stdout.write(line)
            log_file.write(line)
        proc.wait()
    duration = round(time.monotonic() - t0, 1)
    text = log_path.read_text()
    check_py = (repo / "tools" / "check.py").read_text()
    record = {
        "recorder": "check_record.py interim-v1",
        "sha": sha,
        "label": args.label,
        "repo": str(repo),
        "branch": git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
        "command": " ".join(COMMAND),
        "started_at": started.isoformat(timespec="seconds"),
        "duration_s": duration,
        "exit_code": proc.returncode,
        "counts": counts(text),
        "maxfail_1": "--maxfail=1" in check_py,
        "check_py_sha256": hashlib.sha256(check_py.encode()).hexdigest(),
        "head_still_matches": git(repo, "rev-parse", "HEAD") == sha
        and not git(repo, "status", "--porcelain", "--untracked-files=no"),
        "log": str(log_path.relative_to(RECORDS.parents[2])),
        "log_sha256": hashlib.sha256(text.encode()).hexdigest(),
    }
    (RECORDS / f"{sha[:12]}.json").write_text(json.dumps(record, indent=2) + "\n")
    with (RECORDS / "index.jsonl").open("a") as index:
        index.write(json.dumps(record) + "\n")
    print(f"check_record: sha={sha[:12]} exit={proc.returncode} counts={json.dumps(record['counts'])} "
          f"duration={duration}s record={RECORDS / (sha[:12] + '.json')}")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
