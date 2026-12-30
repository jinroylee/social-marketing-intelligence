"""Check product documentation against repository files and physical schemas."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from urllib.parse import unquote


def check_docs(root: Path) -> list[str]:
    """Return broken local links, undocumented tables and invalid instruction symlinks."""
    errors = []
    documents = [*root.joinpath("docs").rglob("*.md"), root / "README.md", root / "GLOSSARY.md", root / "AGENTS.md"]
    for document in documents:
        if not document.is_file():
            errors.append(f"Missing document: {document.relative_to(root)}")
            continue
        for link in re.findall(r"\]\(([^)]+)\)", document.read_text()):
            target = link.strip("<>").split("#", 1)[0]
            if not target or re.match(r"[a-zA-Z][\w+.-]*:", target):
                continue
            target = re.sub(r":\d+$", "", unquote(target))
            if not (document.parent / target).exists():
                errors.append(f"Broken link in {document.relative_to(root)}: {link}")
    model = root / "docs/data-model.md"
    if model.is_file():
        diagram = model.read_text()
        for schema in root.joinpath("src").rglob("schema.sql"):
            for table in re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", schema.read_text()):
                if not re.search(r"\b" + re.escape(table) + r"\s*\{", diagram):
                    errors.append(f"Missing physical ERD table: {table}")
    else:
        errors.append("Missing docs/data-model.md")
    instructions = [root / "AGENTS.md"]
    for directory in ("src", "tools", "docs", "tests", "harness"):
        instructions.extend(root.joinpath(directory).rglob("AGENTS.md"))
    for instruction in instructions:
        sibling = instruction.with_name("CLAUDE.md")
        if not sibling.is_symlink() or sibling.readlink() != Path("AGENTS.md"):
            errors.append(f"Expected relative CLAUDE.md -> AGENTS.md beside {instruction.relative_to(root)}")
    return errors


def _freshness():
    """Load the sibling freshness module from its file, without needing ``tools/`` on ``sys.path``."""
    path = Path(__file__).resolve().with_name("docs_freshness.py")
    name = "smi_docs_freshness"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses resolve annotations through sys.modules
    spec.loader.exec_module(module)
    return module


def main() -> int:
    """Run the installed checks and the freshness check for the repository containing this script.

    Both checks always run. The installed lines come first; each passed line prints only when its own
    check passes. The exit code is 1 when either check fails.
    """
    reconfigure = getattr(sys.stdout, "reconfigure", None)  # a replaced stream can have no such method
    if reconfigure is not None:
        try:
            reconfigure(errors="backslashreplace")
        except ValueError:
            pass
    root = Path(__file__).resolve().parents[1]
    errors = check_docs(root)
    freshness = _freshness()
    lines, code = freshness.run(root)
    print("\n".join(errors) if errors else "Documentation links, physical ERD coverage and instruction symlinks passed.")
    print("\n".join(lines) if lines else freshness.PASSED)
    return 1 if errors or code else 0


if __name__ == "__main__":
    raise SystemExit(main())
