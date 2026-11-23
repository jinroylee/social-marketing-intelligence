#!/usr/bin/env python3
"""Build a light Answerer ticket from a cards file (see harness/templates/answerer-card.md).

Usage: python3 .scratch/pilot-roadmap/tools/answerer_ticket.py <ticket-id> <cards-file>
Writes tools/tickets/<ticket-id>.txt. The ticket names exactly one input (the cards file) and one output
(answers/<ticket-id>-decisions.md), so the Answerer reads little and writes little.
Dispatch it with: tools/dispatch.sh answerer .scratch/pilot-roadmap/tools/tickets/<ticket-id>.txt answer
"""
import sys
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent
MAX_CARD_BYTES = 6000


def build(ticket: str, cards: Path) -> str:
    answer = PILOT / "answers" / f"{ticket}-decisions.md"
    result = PILOT / "dispatch" / f"{ticket}.result.md"
    return (
        f"ANSWERER TASK {ticket} — decide the cards. You are the product owner's stand-in: decide what the product must do. "
        "You know the requirements and the proposals; you do not need the code. Read-only except your answer file.\n"
        f"Input: only {cards}. Do not open any other file, do not run commands, do not search the repository. "
        "If a card lacks a fact you need, answer QUESTION with one line that names it.\n"
        f"Output: write {answer}. Per card: `## <ID>`, then `DECISION:` (option letter or one short rule), `RULE:` (one neutral sentence for the Implementor, no reasons), "
        "`WHY:` (one line). At most 8 lines per card, at most 60 lines in all. Use `ESCALATE: <requirement that must change>` only if every option misses a requirement.\n"
        "Result: the number of cards decided.\n"
        "Secrets rule: never open, cat, grep or otherwise print .env, .env.* or any other untracked secret/credential file; search with `git grep` or with explicit tracked paths only, and never print environment variable values.\n"
        "Completion protocol (herdr; replaces every `orca orchestration` worker_done / ask / escalation instruction above — Orca is no longer used): "
        f"when you finish, write {result} whose FIRST line is exactly one of `DONE`, `QUESTION`, `BLOCKED` or `SPEC CONFLICT: <ID>`, followed by the number of cards decided "
        "(or your question with the options you see). Then end your turn. After a QUESTION, stop and wait: the coordinator answers in this terminal. Do not run any `orca` command.\n"
    )


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__); return 2
    ticket, cards = sys.argv[1], Path(sys.argv[2]).resolve()
    if not cards.is_file():
        print(f"cards file not found: {cards}"); return 1
    size = cards.stat().st_size
    if size > MAX_CARD_BYTES:
        print(f"cards file is {size} bytes; the limit is {MAX_CARD_BYTES}. Shorten the cards (see harness/templates/answerer-card.md)."); return 1
    out = PILOT / "tools" / "tickets" / f"{ticket}.txt"
    out.write_text(build(ticket, cards))
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
