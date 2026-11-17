#!/usr/bin/env python3
"""Render a harness template to a ticket file.
Usage: python3 .scratch/pilot-roadmap/tools/render.py <template-name> <out-name> KEY=VALUE ...
Writes tools/tickets/<out-name>.txt; appends the secrets rule and the herdr completion protocol (result file dispatch/<out-name>.result.md); fails on an unfilled {PLACEHOLDER}."""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
SECRETS = ("Secrets rule: never open, cat, grep or otherwise print .env, .env.* or any other untracked secret/credential "
           "file; search with `git grep` or with explicit tracked paths only, and never print environment variable values.")
text = (R / "harness/templates" / f"{sys.argv[1]}.md").read_text()
values = dict(kv.split("=", 1) for kv in sys.argv[3:])
values.setdefault("SCOPE", ""); values.setdefault("PATHS", "")
out = re.sub(r"\{([A-Z]+)\}", lambda m: values[m.group(1)] if m.group(1) in values else m.group(0), text)
left = re.findall(r"\{[A-Z]+\}", out)
if left: sys.exit(f"unfilled placeholders: {sorted(set(left))}")
dest = R / "tools/tickets" / f"{sys.argv[2]}.txt"
result = f".scratch/pilot-roadmap/dispatch/{sys.argv[2]}.result.md"
completion = (R / "harness/templates/COMPLETION.md").read_text().strip().replace("{RESULT}", result)
dest.write_text(out.rstrip() + "\n" + SECRETS + "\n" + completion + "\n"); print(dest)
