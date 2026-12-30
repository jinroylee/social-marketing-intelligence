"""Check that the holdout tests of a ticket name every (AC, row) pair of the contract.

Usage: holdout_coverage.py TICKET [FIRST_AC LAST_AC]. Python tests: first docstring line `Covers: AC.., E..`.
Node tests: the tags in the test name. Prints missing rows, ACs and rows that the contract does not hold."""
import ast, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import settings  # noqa: E402
R = settings.STATE
t = sys.argv[1]; lo, hi = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 3 else (1, 999)
rows = {}
for line in (R / f"contracts/{t}-contract.md").read_text().splitlines():
    if re.match(r"\| E\d+\b", line):
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        rows[cells[0].split()[0]] = {int(x) for x in re.findall(r"AC(\d+)", cells[-1])}
root = Path(settings.value("holdout")) / t / "tests"
seen, acs, bad, count = {}, set(), [], 0
def tag(text):
    a = {int(x) for x in re.findall(r"AC(\d+)", text)}; acs.update(a)
    for e in re.findall(r"\bE\d+\b", text): seen.setdefault(e, set()).update(a)
for f in sorted(root.rglob("test_*.py")):
    for n in ast.walk(ast.parse(f.read_text())):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_"):
            count += 1; first = (ast.get_docstring(n) or "").split("\n")[0]
            tag(first) if first.startswith("Covers:") else bad.append(f"{f.name}::{n.name}")
for f in sorted(root.rglob("*.test.mjs")):
    names = re.findall(r"\btest\(\s*(['\"`])(.*?)\1", f.read_text(), re.S); count += len(names)
    for _, name in names: tag(name)
scope = {e: {a for a in v if lo <= a <= hi} for e, v in rows.items()}; scope = {e: v for e, v in scope.items() if v}
print("rows in scope", len(scope), "| tests", count)
print("missing rows", sorted((e for e in scope if e not in seen), key=lambda e: int(e[1:])))
print("missing pairs", sorted(f"{e}/AC{a}" for e, v in scope.items() for a in v if e in seen and a not in seen[e]))
print("missing ACs", sorted({a for v in scope.values() for a in v} - acs))
print("rows not in the contract", sorted(set(seen) - set(rows)), "| tests with no Covers line", bad[:10])
