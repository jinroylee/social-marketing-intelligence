#!/usr/bin/env python3
"""Merge Retrospector delta lines into harness/playbook/<role>.jsonl deterministically (harness v2 section 7).

Usage: python3 .scratch/pilot-roadmap/tools/playbook_merge.py <deltas.jsonl> --ticket T [--dry-run]
Each delta: {"op":"add|update|retire","role":...,"lesson_id":...,"text":...,"evidence":[ids],"reason":...}
Rules: a delta without evidence is rejected; every evidence ID must exist in harness/ledger.jsonl;
at most 20 active lessons per role (an add beyond 20 is rejected and reported).
Lesson line: {"id","role","text","evidence","status":"active|retired","added","updated","history":[...]}.
"""
import argparse, json, sys
from datetime import date
from pathlib import Path

H = Path(__file__).resolve().parents[1] / "harness"
p = argparse.ArgumentParser(); p.add_argument("deltas"); p.add_argument("--ticket", required=True); p.add_argument("--dry-run", action="store_true")
a = p.parse_args()
known = {json.loads(l).get("id") for l in (H / "ledger.jsonl").read_text().splitlines() if l.strip()}
books = {}
def book(role):
    if role not in books:
        f = H / "playbook" / f"{role}.jsonl"
        books[role] = [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []
    return books[role]
today = date.today().isoformat(); report = []
for n, line in enumerate(Path(a.deltas).read_text().splitlines(), 1):
    if not line.strip(): continue
    d = json.loads(line); role = d.get("role"); ev = d.get("evidence") or []
    missing = [e for e in ev if e not in known]
    if not ev or missing:
        report.append(f"line {n}: REJECTED (evidence missing/unknown: {missing or 'none'})"); continue
    b = book(role); active = [x for x in b if x["status"] == "active"]
    hist = {"ticket": a.ticket, "op": d["op"], "evidence": ev, "reason": d.get("reason", ""), "date": today}
    if d["op"] == "add":
        if len(active) >= 20:
            report.append(f"line {n}: REJECTED ({role} has 20 active lessons; retire one first)"); continue
        lid = f"{role.upper().replace('-', '')[:6]}-{len(b) + 1:03d}"
        b.append({"id": lid, "role": role, "text": d["text"], "evidence": ev, "status": "active", "added": today, "updated": today, "history": [hist]})
        report.append(f"line {n}: added {lid}")
    else:
        hit = next((x for x in b if x["id"] == d.get("lesson_id")), None)
        if not hit:
            report.append(f"line {n}: REJECTED (no lesson {d.get('lesson_id')} in {role})"); continue
        if d["op"] == "update":
            hit["text"] = d["text"]; hit["evidence"] = sorted(set(hit["evidence"]) | set(ev))
        elif d["op"] == "retire":
            hit["status"] = "retired"
        hit["updated"] = today; hit["history"].append(hist)
        report.append(f"line {n}: {d['op']}d {hit['id']}")
if not a.dry_run:
    for role, b in books.items():
        (H / "playbook" / f"{role}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in b))
print("\n".join(report))
