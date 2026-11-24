#!/usr/bin/env python3
"""Count review votes with the harness v2 section 4.3 rules, as changed by harness v2.1 section 4.3.

Usage: python3 .scratch/pilot-roadmap/tools/tally.py <round-dir>   e.g. reviews/S19-r1
Reads the final ```jsonl blocks of claude-votes.md and validator-vote.md. Prints one line per candidate:
ACCEPT | REJECT | ANSWERER (PRODUCT DECISION) | ANSWERER (split) | INVALID, with the severity rule applied.
Rules: ACCEPT = 2-3 REAL and >=1 REAL with own_repro. REJECT = 2-3 NOT REAL. Any PRODUCT DECISION -> Answerer.
Anything else -> Answerer with reproductions. Severity = most common among REAL votes; tie -> lower (v2.1; was higher).
Each line also shows the Validator's own severity (validator_severity=...) so accepted.md can list it next to the tally
severity; SPREAD marks a two-level difference (BLOCKER vs MINOR). The synthetic-input cap (MINOR at most) is applied by the
voters themselves (REVIEW.md), not here.
"""
import json, re, sys
from collections import Counter
from pathlib import Path

RANK = {"MINOR": 1, "MAJOR": 2, "BLOCKER": 3}

def votes(path: Path):
    blocks = re.findall(r"```jsonl\n(.*?)```", path.read_text(), re.S)
    return [json.loads(l) for l in (blocks[-1] if blocks else "").splitlines() if l.strip()]

d = Path(sys.argv[1])
allv = votes(d / "claude-votes.md") + votes(d / "validator-vote.md")
by = {}
for v in allv:
    by.setdefault(v["candidate"], []).append(v)
for c in sorted(by, key=lambda x: int(re.sub(r"\D", "", x) or 0)):
    vs = by[c]; k = Counter(v["vote"] for v in vs)
    voters = sorted(v["voter"] for v in vs)
    if len(vs) != 3 or len(set(voters)) != 3:
        print(f"{c}: INVALID ({len(vs)} votes from {voters})"); continue
    real = [v for v in vs if v["vote"] == "REAL"]
    sev = ""
    if real:
        cnt = Counter(v["severity"] for v in real); top = max(cnt.values())
        sev = min((s for s, n in cnt.items() if n == top), key=RANK.get)
    if k["PRODUCT DECISION"]:
        res = "ANSWERER (PRODUCT DECISION)"
    elif len(real) >= 2 and any(v.get("own_repro") for v in real):
        res = "ACCEPT"
    elif k["NOT REAL"] >= 2:
        res = "REJECT"
    else:
        res = "ANSWERER (split)"
    vsev = next((v.get("severity") or "-" for v in vs if v["voter"] == "validator"), "-")
    spread = " SPREAD" if sev and vsev in RANK and abs(RANK[sev] - RANK[vsev]) >= 2 else ""
    print(f"{c}: {res} severity={sev or '-'} validator_severity={vsev}{spread} votes={dict(k)} " + " ".join(f"{v['voter']}={v['vote']}/{v.get('severity','-')}{'/repro' if v.get('own_repro') else ''}" for v in vs))
